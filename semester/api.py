"""Semester project: the thin interface to the OEL planner and cost map.

The semester code never copies the OEL algorithms. It calls them:

    plan(start, goals)   the OEL A* planner (astar_pruned, default settings) on the OEL map,
                         starting at `start` and delivering every cell in `goals`
    cost(a, b)           the optimal route cost from cell a to cell b on the OEL map
    cost_map()           the OEL cost map (cost of entering each cell)

Cells are (row, col) tuples. Fuel reserve 0 (the real limit) is used for reference costs, so
that plan() and cost() reproduce the OEL reference values (depot to all five stops = 329).
"""
from __future__ import annotations

import dataclasses

from oel.config import load_config
from oel.search.registry import default_planner
from oel.stamp import stamp
from oel.world.grid import build_cost_map
from oel.world.problem import DeliveryProblem

STAMP = stamp()          # the group names and CMS IDs, for every output of the semester code


def _problem(start, goals, terrain_cost=None):
    """Build the OEL problem. terrain_cost (optional) replaces the terrain costs in the config,
    which is the only cost input the OEL planner reads (oel/world/problem.py builds its cost map from it)."""
    cfg = load_config()
    changes = {"start": tuple(start), "stops": [tuple(g) for g in goals], "fuel_reserve": 0}
    if terrain_cost is not None:
        changes["terrain_cost"] = dict(terrain_cost)
    return DeliveryProblem(dataclasses.replace(cfg, **changes))


def plan(start, goals, terrain_cost=None):
    """The OEL route from `start` that delivers every cell in `goals`. Returns the SearchResult.

    @param terrain_cost: optional terrain-cost dict; None uses the OEL costs
    """
    return default_planner(_problem(start, goals, terrain_cost))


def route_cost(start, goals, result, terrain_cost=None):
    """Cost of an existing route (a SearchResult) under a given terrain-cost map.

    Sums the planner's own step costs along the route, so hills and the other OEL rules are included.

    @param result: a SearchResult from plan()
    @param terrain_cost: terrain-cost dict to price the route with; None uses the OEL costs
    @return total cost of the route under that map
    """
    problem = _problem(start, goals, terrain_cost)
    states, actions = result.path, result.actions
    return float(sum(problem.step_cost(s, a, t) for s, a, t in zip(states[:-1], actions, states[1:])))


def cost(a, b, terrain_cost=None):
    """Optimal OEL route cost from cell a to cell b (a single delivery)."""
    res = default_planner(_problem(a, [b], terrain_cost))
    if not res.solved:
        raise ValueError(f"no route from {a} to {b}")
    return res.cost


def cost_map():
    """The OEL cost map: the cost of entering each cell (inf for blocked cells)."""
    cfg = load_config()
    return build_cost_map(cfg.grid, cfg.terrain_cost)
