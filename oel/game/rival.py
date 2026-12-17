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

from oel.game.minimax import DEFAULT_ORDERING, alphabeta, choose_move
from oel.game.state import from_simulator
from oel.game.window import WAIT, Game
from oel.world.problem import MOVES
from oel.world.simulator import Simulator, greedy_blocker

_MEMO = {}                 # position -> move (a standoff repeats the same position many times)
_MEMO_LIMIT = 200_000


def cached_move(state, depth: int, weights=None, delivery=(5.0, 0.5)):
    """choose_move(state, depth)[0], remembered. The step number only matters near the step limit
    (elsewhere it shifts every win/loss score equally), so it is left out of the key there.
    weights: None = default evaluation weights, or a tuple of (name, value) pairs (our tuned agent).
    The weights and the delivery constants are part of the key: the same position can need a
    different move under different weights. The rival always uses the defaults."""
    cfg = state.ctx.problem.cfg
    w = None if weights is None else dict(weights)
    bonus, penalty = delivery
    if state.step + depth >= cfg.max_steps:
        return choose_move(state, depth, weights=w, delivery_bonus=bonus, delay_penalty=penalty)[0]
    key = (id(state.ctx), state.agent, state.rival, state.delivered_mask, state.fuel, state.target_stop,
           state.path, state.to_move, depth, weights, delivery)
    if key not in _MEMO:
        if len(_MEMO) >= _MEMO_LIMIT:
            _MEMO.clear()
        _MEMO[key] = choose_move(state, depth, weights=w, delivery_bonus=bonus, delay_penalty=penalty)[0]
    return _MEMO[key]


def rival_state(sim):
    """The position as the rival sees it: its turn, with our current plan's next cells."""
    return dataclasses.replace(from_simulator(sim), to_move="rival")


def approach_move(sim, state, exclude=None, must_step: bool = False):
    """First step of a shortest path (4 moves, BFS) from the rival to our nearest planned cell.
    None if it already stands on one, or can't reach any. `exclude`: a cell that is not a goal
    (the patience rule forbids stepping onto our next cell).

    must_step (used ONLY by the patience rule): when the rival already stands on one of our later
    planned cells, return None no longer. Instead it takes the first step of a shortest path to
    ANOTHER planned cell, or, if there is none, any open neighbour that is not our next cell.
    Without this, the walk reports "arrived" and the rule's required move is silently lost
    (the session-4 bug: 223 fallbacks, all of this kind)."""
    goals = (set(state.path) or {state.agent}) - {exclude}
    if sim.rival_pos in goals:
        if not must_step:
            return None
        return _leave_planned_cell(sim, state, goals - {sim.rival_pos}, exclude)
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


def _leave_planned_cell(sim, state, other_goals, forbid):
    """A real step away from a planned cell the rival stands on (see approach_move, must_step)."""
    queue, seen = deque(), {sim.rival_pos, sim.cell}
    for move in MOVES:
        cell = sim.rival_target(move)
        if cell is not None and cell != forbid:
            queue.append((cell, move))
            seen.add(cell)
    while queue:                                  # shortest route to another planned cell
        cell, first = queue.popleft()
        if cell in other_goals:
            return first
        for dr, dc in MOVES.values():
            nxt = (cell[0] + dr, cell[1] + dc)
            if nxt not in seen and sim.cfg.is_free(nxt) and nxt != forbid:
                seen.add(nxt)
                queue.append((nxt, first))
    for move in MOVES:                            # no other planned cell reachable: any open step
        cell = sim.rival_target(move)
        if cell is not None and cell != forbid:
            return move
    return None


def alphabeta_blocker(sim):
    """The real rival: Alpha-Beta in the window around us, as MIN (see the module docstring)."""
    state = rival_state(sim)
    if not Game(state).in_window(state.rival):
        return approach_move(sim, state)
    move = cached_move(state, sim.cfg.rival_depth)
    return None if move == WAIT else move


# ---------------------------------------------------------------- the patient rival (session 4)
# PRE-REGISTRATION. PATIENCE_K = 5 was fixed in code and in the docs BEFORE any patient-rival game
# was played. It is NOT chosen from results. K = 3 and K = 10 are reported only as a sensitivity
# table. Do not change K after seeing results; if it must change, that is a new, labelled variant.
#
# The rule: a "stay turn" is a rival turn after which its cell is the same as before. After
# PATIENCE_K stay turns in a row, its next turn must be a MOVE (not a wait) that does not enter
# our next planned cell. Stays are counted from observed positions, so a blocked move also counts.
# If no move satisfies the rule, the normal Alpha-Beta move is played and the fallback is counted
# and reported (it is never hidden).
PATIENCE_K = 5


def update_stay(last, cell, stay: int) -> int:
    """Consecutive stay turns after observing the rival on `cell` (last = its previous cell)."""
    if last is None:
        return 0
    return stay + 1 if cell == last else 0


def must_move(stay: int, k: int = PATIENCE_K) -> bool:
    """True on the turn after K stay turns in a row (never earlier)."""
    return stay >= k


class _ForcedGame(Game):
    """The window game in which, AT THE ROOT ONLY, the rival may not wait and may not enter the
    cell `forbid` (our next planned cell). Deeper turns are the normal game."""

    def __init__(self, root, forbid):
        super().__init__(root)
        self.forbidden_target = forbid

    def rival_moves(self, state):
        moves = Game.rival_moves(self, state)
        if state == self.root:
            moves = [m for m in moves if m != WAIT and self._target(state, m) != self.forbidden_target]
        return moves

    @staticmethod
    def _target(state, move):
        dr, dc = MOVES[move]
        return (state.rival[0] + dr, state.rival[1] + dc)


def _track(sim) -> dict:
    """Per-game patience bookkeeping, stored on the simulator (one simulator per game)."""
    return sim.__dict__.setdefault("_patience", {"last": None, "stay": 0, "forced": 0, "fallback": 0})


def forced_move(sim, state, k_depth: int):
    """The rule's move, or None if no move satisfies it."""
    forbid = state.path[0] if state.path else None
    if not Game(state).in_window(state.rival):
        return approach_move(sim, state, exclude=forbid, must_step=True)
    game = _ForcedGame(state, forbid)
    move = alphabeta(game, state, k_depth, ordering=DEFAULT_ORDERING)[0]
    return None if move in (None, WAIT) else move


def alphabeta_blocker_patient(sim, k: int = PATIENCE_K):
    """The alphabeta_blocker plus the patience rule above (pre-registered, K = PATIENCE_K)."""
    track = _track(sim)
    track["stay"] = update_stay(track["last"], sim.rival_pos, track["stay"])
    track["last"] = sim.rival_pos
    if not must_move(track["stay"], k):
        return alphabeta_blocker(sim)
    track["forced"] += 1
    move = forced_move(sim, rival_state(sim), sim.cfg.rival_depth)
    if move is None:
        track["fallback"] += 1
        return alphabeta_blocker(sim)
    return move


RIVALS = {"none": None, "greedy_blocker": greedy_blocker, "alphabeta_blocker": alphabeta_blocker,
          "alphabeta_blocker_patient": alphabeta_blocker_patient}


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
