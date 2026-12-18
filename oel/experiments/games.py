"""Part C: play many seeded games in parallel, cached, and classify how each one went.

    rows = play_games([(cfg, seed, rival, settings), ...], log)      # one dict per game

Cache: oel/experiments/cache/games.json (default config) or cache/local/games.json (live change),
keyed by the planning config, slip, seed, rival, agent settings and the code fingerprint.

CLASSIFICATION of every game that was not won (the rules are fixed, applied automatically):
  category  "deadlock (waiting)"    at least half of the last 100 steps were waits
            "stranded"              a loss: no legal move (empty tank away from a station)
            "fuel or detour loop"   the last 100 steps stayed within 30 cells (not waiting)
            "other"                 anything else
  cause     deadlock: "rival parked on a stop" (the rival ends on an undelivered stop),
              "slip next to the rival, then blocked" (a slip with the rival within 2 cells in the
              10 steps before the final waiting began), else "rival blocks the route"
            loss: "fuel stranding after slip-wasted fuel" if slipped moves burned at least as much
              as game-search / detour moves, else "fuel stranding after overrides and detours"
            loop: "going back and forth" ; other: "slip into a dead end" if one happened, else
              "step limit"
A WON game costing more than 1.5 x the plan is an "overrun"; its cause is the largest of the
cost of slipped moves, of waits, and of game-search / detour moves.
"""
from __future__ import annotations

import dataclasses
import os
import time
from concurrent.futures import ProcessPoolExecutor
from concurrent.futures.process import BrokenProcessPool

import numpy as np

from oel.experiments import depcache
from oel.experiments.framework import WORKERS, RowCache, _hash, planning_fingerprint
from oel.game.agent import AgentSettings, run_agent
from oel.game.rival import make_simulator
from oel.search.registry import default_planner
from oel.world.problem import MOVES, DeliveryProblem

CODE = ("oel/game", "oel/search", "oel/world", "oel/config.py", "oel/experiments/games.py")
OVERRUN = 1.5
TAIL = 100


def play(cfg, seed: int, rival: str, settings: AgentSettings):
    """One full game: A* plan, then our decision loop against the rival. Returns (AgentRun, sim)."""
    cfg = dataclasses.replace(cfg, seed=seed)
    problem = DeliveryProblem(cfg)
    plan = default_planner(problem)
    if not plan.solved:
        return None, None
    sim = make_simulator(cfg, problem, np.random.default_rng(seed), rival)
    return run_agent(sim, plan.actions, settings), sim


def _dead_end(cfg, cell) -> bool:
    return sum(cfg.is_free((cell[0] + dr, cell[1] + dc)) for dr, dc in MOVES.values()) <= 1


def classify(cfg, run, sim) -> tuple:
    """(category, cause) by the rules in the module docstring."""
    report, log = run.report, run.log
    detour_log = [e for e in log if e["source"] in ("game", "detour") and not e["slipped"]]
    slip_log = [e for e in log if e["slipped"]]
    if report.outcome == "win":
        if report.total_cost <= OVERRUN * report.planned_cost:
            return "", ""
        costs = {"slips": sum(e["cost"] for e in slip_log),
                 "waits": sum(e["cost"] for e in log if e["intended"] == "WAIT"),
                 "overrides and detours": sum(e["cost"] for e in detour_log if e["intended"] != "WAIT")}
        return "overrun", f"overrun mostly from {max(costs, key=costs.get)}"

    tail = log[-TAIL:]
    if tail and sum(e["intended"] == "WAIT" for e in tail) >= len(tail) / 2:
        left = [s for i, s in enumerate(cfg.stops) if not sim.state[2] >> i & 1]
        if sim.rival_pos in [tuple(s) for s in left]:
            return "deadlock (waiting)", "rival parked on a stop"
        start = len(log) - 1
        while start > 0 and (log[start]["intended"] == "WAIT" or log[start - 1]["intended"] == "WAIT"):
            start -= 1
        near = [e for e in log[max(start - 10, 0):start + 1] if e["slipped"] and e["rival_before"]
                and abs(e["rival_before"][0] - e["from"][0]) + abs(e["rival_before"][1] - e["from"][1]) <= 2]
        return "deadlock (waiting)", "slip next to the rival, then blocked" if near else "rival blocks the route"
    if report.outcome == "loss":
        burnt = lambda entries: sum(max(e["fuel_used"], 0) for e in entries)      # noqa: E731
        slips_first = slip_log and burnt(slip_log) >= burnt(detour_log)
        return "stranded", ("fuel stranding after slip-wasted fuel" if slips_first
                            else "fuel stranding after overrides and detours")
    if tail and len({e["cell"] for e in tail}) <= 30:
        return "fuel or detour loop", "going back and forth"
    if any(_dead_end(cfg, e["cell"]) for e in slip_log):
        return "other", "slip into a dead end"
    return "other", "step limit"


def game_row(cfg, seed: int, rival: str, settings: AgentSettings) -> dict:
    t0 = time.perf_counter()
    run, sim = play(cfg, seed, rival, settings)
    if run is None:
        return {"seed": seed, "outcome": "no plan"}
    report, log = run.report, run.log
    category, cause = classify(cfg, run, sim)
    refuel = {tuple(c) for c in cfg.refuel_cells()}
    kinds = [r["kind"] for r in report.replans]
    first = next((k for k, e in enumerate(log) if e["delivered"] > 0), None)
    return {"seed": seed, "outcome": report.outcome, "end_reason": report.end_reason,
            "cost": report.total_cost, "planned_cost": report.planned_cost, "steps": report.steps,
            "slips": report.slips, "failed_moves": report.failed_moves, "waits": report.waits,
            "triggers": run.triggers, "rejoin": kinds.count("rejoin"),
            "full_replans": sum(k.startswith("full") for k in kinds),
            "game_overrides": kinds.count("game_override"), "detours": kinds.count("detour"),
            "recharges": sum(1 for e in log if e["cell"] != e["from"] and e["cell"] in refuel),
            "deliveries": bin(sim.state[2]).count("1"),
            "patience_forced": sim.__dict__.get("_patience", {}).get("forced", 0),
            "patience_fallbacks": sim.__dict__.get("_patience", {}).get("fallback", 0),
            "first_delivery_cost": None if first is None else sum(e["cost"] for e in log[:first + 1]),
            "category": category, "cause": cause, "runtime_s": round(time.perf_counter() - t0, 3)}


def _job(args):                      # top level, so worker processes can import it
    return game_row(*args)


def _key(cfg, seed, rival, settings, code) -> str:
    return _hash({"cfg": planning_fingerprint(cfg), "slip": cfg.slip, "seed": seed, "rival": rival,
                  "settings": dataclasses.asdict(settings), "depth": cfg.rival_depth,
                  "sim": [cfg.max_steps, cfg.rejoin_radius, cfg.failed_move_cost], "code": code})


def play_games(jobs, log=None, workers: int = WORKERS) -> list:
    """jobs: (cfg, seed, rival, settings). One row per job, from the cache where possible."""
    if not jobs:
        return []
    code = depcache.code_fingerprint(CODE)
    cache = RowCache("games")
    keys = [_key(*job, code) for job in jobs]
    todo = {k: job for k, job in zip(keys, jobs) if cache.get(k) is None}
    if todo:
        t0 = time.perf_counter()
        done = 0
        try:
            with ProcessPoolExecutor(min(workers, len(todo), os.cpu_count() or 1)) as pool:
                for n, (key, row) in enumerate(zip(todo, pool.map(_job, todo.values())), 1):
                    cache.put(key, row)
                    done = n
                    if n % 20 == 0:
                        cache.save()
                        if log:
                            log.info("games: %d/%d (%.0f s)", n, len(todo), time.perf_counter() - t0)
        except BrokenProcessPool:
            # a worker died (on this laptop: memory pressure, WinError 6). The games are deterministic,
            # so the rest are played here, one at a time: same results, slower.
            if log:
                log.warning("worker pool broke after %d games; playing the rest serially", done)
            for key in list(todo)[done:]:
                cache.put(key, _job(todo[key]))
        cache.save()
        if log:
            log.info("games: played %d in %.0f s, %d from the cache", len(todo),
                     time.perf_counter() - t0, len(jobs) - len(todo))
    return [dict(cache.get(k)) for k in keys]
