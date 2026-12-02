"""Part C: our move ordering for Alpha-Beta, as separate layers that can be switched on and off.

Alpha-Beta prunes most when the best move is tried FIRST. Ordering only decides what is SEARCHED
first: it never changes the value, and (see minimax.py) never the chosen move either.

    ordering = Ordering(game, **VARIANTS["ours"])
    ordering.order(state, moves, ply)      -> the same moves, most promising first
    ordering.record_cutoff(move, ply)      (killer layer learns)
    ordering.record_best(state, move)      (iterative-deepening layer learns)

Layers, and why each should help on OUR map:
  none      The fixed order N, S, E, W, TUNNEL, WAIT. The baseline: no knowledge at all.
  static    A cheap guess without searching. Our stops are mostly many moves away, so "gets closer
            to the next stop" (true move distance round walls and tunnels, not Manhattan, which
            points into walls on a 28.5%-blocked grid) is usually a good move. When fuel is short,
            moves towards a station or the depot first. WAIT last: it makes no progress.
            For the rival: moves towards our planned path first, because a blocker hurts by
            standing on our route. Its WAIT is scored like any move (a rival already on our path
            should stay there).
  killer    A move that caused a cutoff in one branch usually does in a sibling branch at the same
            ply too: the positions differ by one or two cells, and "the rival steps onto the
            corridor" refutes many of our moves at once. We keep 2 per ply.
  iterative Search depth 1, 2, ..., d and try the previous iteration's best move first (at the
            root, and at inner nodes through a small table state -> best move). A depth d-1 search
            is a much better guess than the static score because it has seen the rival's answers,
            and it costs little: it is several times smaller than the depth-d search.
  table     (reported separately) The transposition table is NOT ordering: it reuses VALUES of
            positions reached by different move orders (on a grid, N-then-E = E-then-N). It lives
            in minimax.py; the flag is here so a variant is described in one place.
"""
from __future__ import annotations

import math

from oel.world.problem import MOVES, TUNNEL

FIXED_ORDER = ("N", "S", "E", "W", TUNNEL, "WAIT")      # the "none" baseline
FIXED_RANK = {move: i for i, move in enumerate(FIXED_ORDER)}
WAIT = "WAIT"
KILLERS_PER_PLY = 2

# the variants compared in the experiment (name -> the layers switched on)
VARIANTS = {
    "none": {},
    "static": {"static": True},
    "static+killer": {"static": True, "killer": True},
    "ours": {"static": True, "killer": True, "iterative": True},
    "ours+table": {"static": True, "killer": True, "iterative": True, "table": True},
}


class Ordering:
    """The ordering of ONE search (it remembers killers and best moves while that search runs)."""

    def __init__(self, game, static=False, killer=False, iterative=False, table=False):
        self.game = game
        self.static = static
        self.killer = killer
        self.iterative = iterative
        self.table = table
        self.killers = {}         # ply -> [move, move], newest first
        self.best_moves = {}      # state -> the best move found there earlier

    # ------------------------------------------------------------ the order
    def order(self, state, moves: list, ply: int) -> list:
        """Best guess first: previous best move, then killers, then static (or the fixed order).
        sorted() is stable and every key ends in a fixed rank, so the order is deterministic."""
        if self.static:
            score = self.agent_score if state.to_move == "agent" else self.rival_score
            ordered = sorted(moves, key=lambda m: score(state, m) + (FIXED_RANK[m],))
        else:
            ordered = sorted(moves, key=FIXED_RANK.__getitem__)
        front = []
        if self.iterative and state in self.best_moves:
            front.append(self.best_moves[state])
        if self.killer:
            front += self.killers.get(ply, [])
        if not front:
            return ordered
        first = []
        for move in front:
            if move in ordered and move not in first:
                first.append(move)
        return first + [m for m in ordered if m not in first]

    # ------------------------------------------------------------ static scores (lower = earlier)
    def agent_score(self, state, move) -> tuple:
        ctx = state.ctx
        if move == WAIT:
            return (2, 0)                                     # always last
        cell = self.game.world.transition(state.agent, move)[0]
        cfg = ctx.problem.cfg
        # "fuel is low" = less spare fuel (after reaching a refuel point) than the planning reserve
        if cfg.use_fuel and state.fuel - ctx.fuel_need[state.agent] < cfg.fuel_reserve:
            if ctx.fuel_need[cell] < ctx.fuel_need[state.agent] or ctx.problem.is_refuel_point(cell):
                return (0, float(ctx.fuel_need[cell]))        # heading to fuel: first
        if state.target_stop is None:
            return (1, 0)
        distance = ctx.agent_steps[state.target_stop][cell]
        return (1, float(distance) if not math.isinf(distance) else 1e9)

    def rival_score(self, state, move) -> tuple:
        """(distance from the rival's new cell to our planned path, how late we reach that cell)."""
        r, c = state.rival
        if move != WAIT:
            r, c = r + MOVES[move][0], c + MOVES[move][1]
        cells = state.path or (state.agent,)                  # off the plan: head for us
        return min((abs(r - pr) + abs(c - pc), j) for j, (pr, pc) in enumerate(cells))

    # ------------------------------------------------------------ learning during the search
    def record_cutoff(self, move, ply: int) -> None:
        if not self.killer:
            return
        slot = self.killers.setdefault(ply, [])
        if move not in slot:
            slot.insert(0, move)
            del slot[KILLERS_PER_PLY:]

    def record_best(self, state, move) -> None:
        if self.iterative:
            self.best_moves[state] = move
