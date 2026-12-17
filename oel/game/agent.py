"""Part C: our decision loop. It looks at the REAL state again before every step.

    run = run_agent(sim, plan_actions, AgentSettings.from_config(cfg))
    run.report   -> the simulator's RunReport (replans: rejoin, full, game_override, detour)
    run.log      -> one dict per step (what we meant to do, what happened)

Each step (receding horizon: decide one move, execute it, look again):
  1. DEADLOCK rule: after `stall_limit` waits in a row, replan with the rival's cell as a wall and
     follow that detour for a few steps without game search. If that finds nothing, or we stall
     again before delivering anything, also wall the rival's four neighbours. (Walling MORE can
     never find a route that walling less could not, so the second stage mainly helps in the
     "stalled again" case: it forces a wider berth.)
  2. Rival NEAR (within near_agent of our cell or of our next near_path planned cells):
     Alpha-Beta (agent_depth) on the window game picks the move: a "game-search override".
  3. Otherwise follow the A* plan. Off the plan (a slip, an override): rejoin it if we are still
     in its corridor (within cfg.rejoin_radius of a remaining cell), else a full A* replan. A
     full replan also when no rejoin exists (the plan became impossible).

A "slip" is an intended move replaced by a perpendicular one. A "replan trigger" is any step
where the real state differs from the state predicted for the intended move (slip or failed move).
"""
from __future__ import annotations

import dataclasses
import time
from dataclasses import dataclass

from oel.game.rival import cached_move
from oel.game.state import from_simulator
from oel.game.window import WAIT
from oel.search.registry import default_planner
from oel.search.uninformed import ucs
from oel.world.problem import MOVES
from oel.world.simulator import RejoinReplanner, RunReport


@dataclass(frozen=True)
class AgentSettings:
    depth: int = 4
    near_agent: int = 2
    near_path: int = 3
    stall_limit: int = 3
    anti_stall: bool = True          # the deadlock rule
    use_game: bool = True            # False = plain replanner (rejoin / wait / full)
    detour_hold: int = 8             # steps a detour is followed without game search
    # tuned evaluation weights for OUR game search (None = DEFAULT_WEIGHTS), as sorted (name, value)
    # pairs so the settings stay hashable; and the two delivery constants (bonus, delay penalty)
    weights: tuple | None = None
    delivery: tuple = (5.0, 0.5)

    @classmethod
    def from_config(cls, cfg, **changes) -> "AgentSettings":
        base = cls(depth=cfg.agent_depth, near_agent=cfg.near_agent, near_path=cfg.near_path,
                   stall_limit=cfg.stall_limit)
        return dataclasses.replace(base, **changes)


@dataclass
class AgentRun:
    report: RunReport
    log: list                        # one dict per step
    triggers: int                    # steps where the real state differed from the prediction


def _distance(a, b) -> int:
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


class Agent:
    def __init__(self, sim, plan_actions, settings: AgentSettings):
        self.sim = sim
        self.s = settings
        self.replanner = RejoinReplanner(default_planner, ucs, sim.cfg.rejoin_radius)
        self.log = []
        self.replans = []
        self.triggers = 0
        self.waits_in_row = 0
        self.stalls = 0              # deadlock-rule uses since the last delivery
        self.hold = 0                # steps left in a detour
        # a standoff asks for the same failing detour hundreds of times. (cell, delivered, walls,
        # reserve) -> the most fuel it has failed with: with the same or LESS fuel it must fail
        # again (more fuel is never worse), so that search is skipped. Exact, not a heuristic.
        self.no_detour = {}
        self._set_plan(list(plan_actions))

    # ------------------------------------------------------------ the plan
    def _set_plan(self, actions) -> None:
        self.plan = actions
        self.states = self.sim.predict(actions)
        self.i = 0
        self._publish(0)

    def _publish(self, index: int) -> None:
        """Tell the simulator which plan we are on (the rival and the game state read it)."""
        self.sim.plan, self.sim.plan_states, self.sim.plan_index = self.plan, self.states, index

    def _record_replan(self, kind: str, nodes: int, t0: float) -> None:
        self.replans.append({"step": self.sim.steps, "kind": kind, "nodes": nodes,
                             "runtime_s": time.perf_counter() - t0})

    def on_plan(self) -> bool:
        return self.i < len(self.plan) and self.sim.state == self.states[self.i]

    def in_corridor(self) -> bool:
        return any(_distance(self.sim.cell, s[:2]) <= self.sim.cfg.rejoin_radius for s in self.states[self.i:])

    def rival_near(self) -> bool:
        rival = self.sim.rival_pos
        if rival is None:
            return False
        if _distance(rival, self.sim.cell) <= self.s.near_agent:
            return True
        ahead = self.states[self.i + 1:self.i + 1 + self.s.near_path]
        return any(_distance(rival, s[:2]) <= self.s.near_agent for s in ahead)

    # ------------------------------------------------------------ the deadlock rule
    def _detour(self) -> None:
        t0 = time.perf_counter()
        self.waits_in_row = 0
        rival = self.sim.rival_pos
        if rival is None:
            return
        cell = {rival}
        wider = cell | {(rival[0] + dr, rival[1] + dc) for dr, dc in MOVES.values()}
        attempts = [cell, wider] if self.stalls == 0 else [wider, cell]
        self.stalls += 1
        for walls in attempts:
            for problem in (self.sim.problem, self.sim.world):          # with, then without the reserve
                row, col, mask, fuel = self.sim.state
                key = (row, col, mask, frozenset(walls), problem.reserve)
                if fuel <= self.no_detour.get(key, -1):
                    continue
                res = default_planner(problem.replan_from(self.sim.state, extra_blocked=walls - {self.sim.cell}))
                if not res.solved:
                    self.no_detour[key] = fuel
                else:
                    self._set_plan(list(res.actions))
                    self.hold = self.s.detour_hold
                    self._record_replan("detour", res.nodes_expanded, t0)
                    return

    # ------------------------------------------------------------ choose one action
    def decide(self):
        """(action or None = wait, source). Replans as a side effect. ("", "stranded") if no plan."""
        if self.s.anti_stall and self.waits_in_row >= self.s.stall_limit:
            self._detour()
        if self.s.use_game and self.hold == 0 and self.rival_near():
            t0 = time.perf_counter()
            self._publish(self.i)
            move = cached_move(from_simulator(self.sim), self.s.depth,
                               weights=self.s.weights, delivery=self.s.delivery)
            self._record_replan("game_override", 0, t0)
            return (None if move == WAIT else move), "game"

        source = "detour" if self.hold else "plan"
        used_up = self.i >= len(self.plan)
        off = not used_up and self.sim.state != self.states[self.i]
        blocked = not used_up and not off and self.plan[self.i] not in self.sim.legal_actions()
        if off or used_up or blocked:
            t0 = time.perf_counter()
            new = None
            if not used_up and (blocked or self.in_corridor()):
                new = self.replanner._rejoin(self.sim, self.plan, self.states, self.i, blocked)
            if new is None and blocked:
                return None, source                       # only the rival is in the way: wait
            if new is None:
                new = self.replanner._full(self.sim)
            if new is None:
                return None, "stranded"
            actions, kind, nodes = new
            self._set_plan(list(actions))
            self._record_replan(kind, nodes, t0)
            if not self.plan or self.plan[0] not in self.sim.legal_actions():
                return None, source
        return self.plan[self.i], source

    # ------------------------------------------------------------ execute it
    def act(self, action, source: str) -> None:
        sim = self.sim
        before, rival_before, cost_before = sim.state, sim.rival_pos, sim.total_cost
        follows = action is not None and self.i < len(self.plan) and before == self.states[self.i] \
            and action == self.plan[self.i]
        entry = {"step": sim.steps + 1, "source": source, "intended": action or WAIT, "from": before[:2],
                 "rival_before": rival_before, "slipped": False, "failed": False, "fuel_used": 0}
        self._publish(self.i + 1 if follows else self.i)  # what the rival sees as "our next cells"
        if action is None:
            sim.wait()
            self.waits_in_row += 1
        else:
            predicted = sim.world.result(before, action) if action in sim.legal_actions() else before
            info = sim.step(action)
            entry.update(slipped=info.slipped, failed=info.failed, fuel_used=info.fuel_used)
            self.triggers += sim.state != predicted
            self.waits_in_row = 0 if not info.failed else self.waits_in_row
        if self.i + 1 < len(self.states) and sim.state == self.states[self.i + 1] and action is not None:
            self.i += 1
        if sim.state[2] != before[2]:
            self.stalls = 0                               # a delivery: progress was made
        self.hold = max(self.hold - 1, 0)
        entry.update(cell=sim.cell, fuel=sim.state[3], cost=sim.total_cost - cost_before,
                     delivered=bin(sim.state[2]).count("1"), rival_after=sim.rival_pos)
        self.log.append(entry)

    def run(self) -> AgentRun:
        sim = self.sim
        planned = sim.plan_cost(self.plan)
        start_cost, start_steps = sim.total_cost, sim.steps
        while not sim.done:
            action, source = self.decide()
            if source == "stranded":
                sim.outcome, sim.end_reason = "loss", "stranded: no plan can finish from here"
                break
            self.act(action, source)
        total = sim.total_cost - start_cost
        extra = total - planned if sim.outcome == "win" else float("nan")
        report = RunReport(sim.outcome, total, planned, extra, sim.steps - start_steps,
                           sum(e["slipped"] for e in self.log),
                           sum(e["failed"] for e in self.log),
                           sum(e["intended"] == WAIT for e in self.log), sim.end_reason, self.replans,
                           list(sim.agent_path), list(sim.rival_path), list(sim.timeline))
        return AgentRun(report, self.log, self.triggers)


def run_agent(sim, plan_actions, settings: AgentSettings | None = None) -> AgentRun:
    return Agent(sim, plan_actions, settings or AgentSettings.from_config(sim.cfg)).run()
