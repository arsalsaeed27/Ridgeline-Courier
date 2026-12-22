"""Semester Task 1: the blocker rival with a 7x7 window centred on the VEHICLE (brief: "a 7 x 7 window around
your vehicle"). Searches inside it with the OEL's Alpha-Beta (rival = MIN on our evaluation, zero-sum).

ASSUMPTIONS, stated in the code and the output:
  * rival type: BLOCKER, search depth 6, both taken from the OEL instance (cfg.rival_policy and
    cfg.rival_depth in data/instance_38bfda97.json). The semester instance file names no rival type or depth.
  * what the rival observes: our position, the cells of our planned route ahead (the next PATH_LEN), and the
    7x7 window around us. It does not know our slips in advance.
  * if the rival is outside the 7x7 window around us, it walks one step towards our planned route.
"""
from __future__ import annotations

import math
from collections import deque

from oel.game.minimax import DEFAULT_ORDERING, alphabeta
from oel.game.state import make_state
from oel.game.window import WAIT, Game
from oel.world.problem import MOVES

RIVAL_WINDOW = 7          # the brief's example window size
PATH_LEN = 8              # the next planned cells the rival is given


def _walk_step(cfg, rival, goals, blocked):
    """First move of a shortest path (4-neighbour BFS over the real map) from the rival to any goal.
    `blocked` cells (the vehicle's cell) cannot be entered. None if no goal is reachable."""
    if rival in goals:
        return None
    queue = deque()
    seen = {rival}
    for name, (dr, dc) in MOVES.items():
        cell = (rival[0] + dr, rival[1] + dc)
        if cfg.is_free(cell) and cell not in blocked:
            queue.append((cell, name))
            seen.add(cell)
    while queue:
        cell, first = queue.popleft()
        if cell in goals:
            return first
        for dr, dc in MOVES.values():
            nxt = (cell[0] + dr, cell[1] + dc)
            if nxt not in seen and cfg.is_free(nxt) and nxt not in blocked:
                seen.add(nxt)
                queue.append((nxt, first))
    return None


def rival_move(ctx, cfg, vehicle_cell, vehicle_path, rival, depth, fuel=None):
    """The rival's move this turn: a direction name, "WAIT" / None to stay, or None if nothing applies.

    @param ctx: GameContext for the map (semester/api problem context)
    @param cfg: the OEL config (is_free, rival depth)
    @param vehicle_cell: our vehicle's current cell
    @param vehicle_path: the cells of our planned route still ahead (the next PATH_LEN are used)
    @param rival: the rival's cell
    @param depth: Alpha-Beta search depth (the instance's rival depth)
    @return the move name chosen by the rival (or None to stay)
    """
    path = tuple(vehicle_path[:PATH_LEN])
    state = make_state(ctx, agent=vehicle_cell, rival=rival, path=path, fuel=fuel, to_move="rival")
    # the OEL window game is centred on the root's agent: here the VEHICLE (7x7 = radius 3)
    game = Game(state, width=RIVAL_WINDOW)
    if not game.in_window(rival):
        # the rival is outside the 7x7 window around us: it has no useful move there, so it walks
        # towards our planned route (the same walk the OEL rival uses)
        goals = set(vehicle_path) or {vehicle_cell}
        return _walk_step(cfg, rival, goals, {vehicle_cell})
    move, _value, _stats = alphabeta(game, state, depth, -math.inf, math.inf, ordering=DEFAULT_ORDERING)
    return None if move in (None, WAIT) else move
