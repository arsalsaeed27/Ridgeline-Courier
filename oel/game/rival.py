"""Part C: the rival policies for the simulator.

A rival policy is policy(sim) -> "N" / "S" / "E" / "W" / None (stay), called after each of our
steps. The movement rules are the simulator's: one cell per turn, no fuel, never into our cell.

    make_simulator(cfg, problem, rng, "alphabeta_blocker")     # RIVALS: none, greedy_blocker, ...

alphabeta_blocker, the real rival:
  - it builds the 9x9 window game around the current positions and picks its move with Alpha-Beta
    at the instance's rival depth (cfg.rival_depth = 6), as the MIN player: it minimises OUR
    evaluation (zero-sum).
  - ASSUMPTION, what the rival observes: our position, our fuel, the delivered parcels and the
    next 8 cells of our CURRENT plan (and the stop that plan delivers next). A blocker aims for
    our route, so it is given the route. It does not know the random slips in advance.
  - ADDED RULE, outside the window: the window is centred on us, so a rival outside it has no
    useful move there (it could never come closer). It then walks one step along a shortest path
    to the nearest of our next planned cells.
greedy_blocker is the old placeholder (oel/world/simulator.py), kept for comparison. It is still
the Simulator's default, so the cached Part D simulations and the saved game positions don't change.
"""
from __future__ import annotations

import dataclasses
from collections import deque

from oel.game.minimax import choose_move
from oel.game.state import from_simulator
from oel.game.window import WAIT, Game
from oel.world.problem import MOVES
from oel.world.simulator import Simulator, greedy_blocker

_MEMO = {}                 # position -> move (a standoff repeats the same position many times)
_MEMO_LIMIT = 200_000


def cached_move(state, depth: int):
    """choose_move(state, depth)[0], remembered. The step number only matters near the step limit
    (elsewhere it shifts every win/loss score equally), so it is left out of the key there."""
    cfg = state.ctx.problem.cfg
    if state.step + depth >= cfg.max_steps:
        return choose_move(state, depth)[0]
    key = (id(state.ctx), state.agent, state.rival, state.delivered_mask, state.fuel, state.target_stop,
           state.path, state.to_move, depth)
    if key not in _MEMO:
        if len(_MEMO) >= _MEMO_LIMIT:
            _MEMO.clear()
        _MEMO[key] = choose_move(state, depth)[0]
    return _MEMO[key]


def rival_state(sim):
    """The position as the rival sees it: its turn, with our current plan's next cells."""
    return dataclasses.replace(from_simulator(sim), to_move="rival")


def approach_move(sim, state):
    """First step of a shortest path (4 moves, BFS) from the rival to our nearest planned cell.
    None if it already stands on one, or can't reach any."""
    goals = set(state.path) or {state.agent}
    if sim.rival_pos in goals:
        return None
    queue, seen = deque(), {sim.rival_pos, sim.cell}
    for move in MOVES:
        cell = sim.rival_target(move)
        if cell is not None:
            queue.append((cell, move))
            seen.add(cell)
    while queue:
        cell, first = queue.popleft()
        if cell in goals:
            return first
        for dr, dc in MOVES.values():
            nxt = (cell[0] + dr, cell[1] + dc)
            if nxt not in seen and sim.cfg.is_free(nxt):
                seen.add(nxt)
                queue.append((nxt, first))
    return None


def alphabeta_blocker(sim):
    """The real rival: Alpha-Beta in the window around us, as MIN (see the module docstring)."""
    state = rival_state(sim)
    if not Game(state).in_window(state.rival):
        return approach_move(sim, state)
    move = cached_move(state, sim.cfg.rival_depth)
    return None if move == WAIT else move


RIVALS = {"none": None, "greedy_blocker": greedy_blocker, "alphabeta_blocker": alphabeta_blocker}


def make_simulator(cfg, problem, rng, rival: str | None = None, on_step=None) -> Simulator:
    """A Simulator with the named rival (default: cfg.rival_policy)."""
    rival = cfg.rival_policy if rival is None else rival
    policy = RIVALS[rival]
    if policy is None:
        sim = Simulator(cfg, problem, rng, use_rival=False, on_step=on_step)
        # placing a rival uses one random draw; use it here too, so that runs with and without a
        # rival see the same random numbers for the slips (paired comparisons)
        sim._place_rival()
        return sim
    return Simulator(cfg, problem, rng, rival_policy=policy, on_step=on_step)
