"""Risk-aware road costs (semester Task 3, part 2): each road cell's cost c becomes c * (1 + lambda * P(delay)).

P(delay) is the exact marginal P(delay = yes | weather and rush hour of the time slot), from pgmpy
VariableElimination; vehicle_condition and driver_fatigue are summed out with their counted priors.
lambda = risk_lambda = 0.7 from semester/data/semester_38bfda97.json.

Slot conditions: the instance file has no weather or rush-hour schedule, so the schedule below is OUR
assumption (illustrative, not from the instance). Only road cells (terrain code 0) are multiplied; grass,
mud and ford keep their OEL costs, as the brief describes road costs.

Routes: a short Dijkstra (uniform-cost search) written here over the OEL terrain cost map. It ignores
hills and fuel, so the comparison isolates the risk factor. It is not the OEL planner.

Run:  venv\\Scripts\\python.exe -m semester.risk.riskcost
"""
from __future__ import annotations

import heapq
import json
from pathlib import Path

import numpy as np

from oel.config import load_config
from oel.stamp import stamp
from oel.world.grid import build_cost_map
from semester.risk.exact import default_model, exact

ROOT = Path(__file__).resolve().parents[2]
PROJECT_PATH = ROOT / "semester" / "data" / "semester_38bfda97.json"
ROAD = 0                                 # terrain code for road in the OEL grid
RAIN_SLOTS = {3, 4, 5}                   # OUR assumption: rain in slots 3-5
RUSH_SLOTS = {1, 2, 5, 6}                # OUR assumption: rush hour in slots 1-2 and 5-6
HORIZON = 8


def risk_lambda():
    """lambda from the semester instance file (0.7)."""
    return float(json.loads(PROJECT_PATH.read_text(encoding="utf-8"))["project_extension"]["risk_lambda"])


def slot_conditions(slot):
    """(weather, rush_hour) for a slot, as 0/1 values, from the schedule above."""
    return int(slot in RAIN_SLOTS), int(slot in RUSH_SLOTS)


def p_delay_for_slot(model, slot):
    """Exact P(delay = yes) for the slot's weather and rush hour, from pgmpy.

    @param model: the counted network
    @param slot: time slot index
    @return probability of delay
    """
    weather, rush = slot_conditions(slot)
    return exact(model, "delay", {"weather": weather, "rush_hour": rush})


def risk_cost_map(cost_map, grid, factor):
    """Copy of the cost map with every road cell multiplied by the factor.

    @param cost_map: OEL cost map (cost of entering each cell)
    @param grid: OEL terrain grid (codes: 0 road, 1 grass, 2 mud, 3 ford, -1 blocked)
    @param factor: 1 + lambda * P(delay)
    @return new cost map (the input is not changed)
    """
    out = cost_map.astype(float).copy()
    out[grid == ROAD] *= factor
    return out


def ucs(cost_map, start, goal):
    """Uniform-cost search (Dijkstra) from start to goal over 4-neighbour moves.

    @param cost_map: 2-D array; entering a cell costs its value; inf means blocked
    @param start: (row, col)
    @param goal: (row, col)
    @return (total cost, list of cells from start to goal), or (inf, []) if unreachable
    """
    n = cost_map.shape[0]
    best = {start: 0.0}
    parent = {start: None}
    heap = [(0.0, start)]
    while heap:
        d, cell = heapq.heappop(heap)
        if cell == goal:
            path = []
            while cell is not None:
                path.append(cell)
                cell = parent[cell]
            return d, path[::-1]
        if d > best[cell]:
            continue
        r, c = cell
        for nr, nc in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
            if 0 <= nr < n and 0 <= nc < n and np.isfinite(cost_map[nr, nc]):
                nd = d + cost_map[nr, nc]
                if nd < best.get((nr, nc), float("inf")):
                    best[(nr, nc)] = nd
                    parent[(nr, nc)] = cell
                    heapq.heappush(heap, (nd, (nr, nc)))
    return float("inf"), []


def path_cost(cost_map, path):
    """Sum of the cost-map values of every cell entered along the path (the start cell is not charged)."""
    return float(sum(cost_map[r, c] for (r, c) in path[1:]))


def points():
    """The depot and the five delivery stops, as (row, col) cells."""
    cfg = load_config()
    return [tuple(cfg.start)] + [tuple(s) for s in cfg.stops]


def find_changes(model=None):
    """For every slot and every pair of points, compare the cheapest route under plain and risk-aware costs.

    @return (rows, lambda, plain map, grid, list of slot factors) where rows describe every pair that changed
    """
    model = model or default_model()
    cfg = load_config()
    grid = np.asarray(cfg.grid)
    plain = build_cost_map(cfg.grid, cfg.terrain_cost)
    lam = risk_lambda()
    pts = points()
    changed, factors = [], {}
    for slot in range(HORIZON):
        p = p_delay_for_slot(model, slot)
        factor = 1.0 + lam * p
        factors[slot] = (p, factor)
        risky = risk_cost_map(plain, grid, factor)
        for i, a in enumerate(pts):
            for b in pts[i + 1:]:
                c_plain, route_plain = ucs(plain, a, b)
                c_risk, route_risk = ucs(risky, a, b)
                if route_plain != route_risk:
                    # a real change: the plain route is strictly more expensive under risk costs
                    # (equal-cost ties can give different routes without any change of preference)
                    plain_under_risk = path_cost(risky, route_plain)
                    risk_cost = path_cost(risky, route_risk)
                    if plain_under_risk > risk_cost + 1e-9:
                        changed.append({"slot": slot, "from": a, "to": b,
                                        "plain_route": route_plain, "plain_cost": path_cost(plain, route_plain),
                                        "risk_route": route_risk, "risk_cost": risk_cost,
                                        "plain_route_risk_cost": plain_under_risk})
    return changed, lam, factors, plain, grid


def main():
    """Print the slot factors, then report every route that changes, or say that none changed."""
    changed, lam, factors, plain, grid = find_changes()
    print(stamp())
    print(f"lambda = {lam} (semester instance file); road cells x (1 + lambda * P(delay)); "
          "P(delay) exact from pgmpy per slot")
    print("slot conditions (OUR assumption): rain in slots 3-5; rush hour in slots 1-2 and 5-6")
    for slot, (p, f) in factors.items():
        print(f"  slot {slot}: P(delay)={p:.4f}, road factor={f:.4f}")
    if not changed:
        print("no pair of points changes its cheapest route under the risk-aware cost, in any slot.")
    else:
        print(f"{len(changed)} (slot, pair) combinations change their cheapest route. The factor is the same "
              "for every road cell in a slot, but grass, mud and ford keep their costs, so the trade-off "
              "between road and non-road cells shifts with the slot.")
        first = changed[0]
        print(f"first example: slot {first['slot']}, from {first['from']} to {first['to']}")
        print(f"  plain route ({len(first['plain_route'])} cells), plain cost {first['plain_cost']:.1f}:")
        print("   ", first["plain_route"])
        print(f"  risk-aware route ({len(first['risk_route'])} cells), risk-aware cost {first['risk_cost']:.3f}:")
        print("   ", first["risk_route"])
        print(f"  the plain route under risk-aware costs: {first['plain_route_risk_cost']:.3f} "
              f"(so the risk-aware route is cheaper by {first['plain_route_risk_cost'] - first['risk_cost']:.3f})")
    print(stamp())
    return changed


if __name__ == "__main__":
    main()
