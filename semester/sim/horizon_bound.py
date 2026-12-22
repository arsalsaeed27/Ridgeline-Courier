"""Travel-bound check for the 43-parcel day (semester Task 4, part 1b). Read-only: writes only its own table.

Per-parcel cost (as specified): depot -> origin + origin -> destination, both through semester/api.py cost()
(the OEL planner, fuel reserve 0). Method for the split:
  1. greedy: parcels in decreasing standalone cost, each to the vehicle with the smallest load so far;
  2. local swap: exchange two parcels between two vehicles while that reduces (max load, sum of squared loads).
  The split is measured against the horizon: 5 vehicles x 8 slots x 100 cost units = 4,000 units in total,
  800 per vehicle.
Served within 800: for the best split, each vehicle takes its parcels cheapest first until the next one would
exceed 800; the number of parcels taken is reported.

Run:  venv\\Scripts\\python.exe -m semester.sim.horizon_bound
"""
from __future__ import annotations

import json
import time
from pathlib import Path

from oel.stamp import stamp
from semester import api
from semester.csp.model import SLOT_LENGTH, load_daily

ROOT = Path(__file__).resolve().parents[2]
PARCELS_PATH = ROOT / "semester" / "data" / "parcels_38bfda97.json"
TABLE_PATH = ROOT / "semester" / "report" / "tables" / "horizon_bound.md"


def standalone_costs(parcels):
    """Cost of each parcel's own trip: depot -> origin plus origin -> destination (OEL planner, reserve 0)."""
    from oel.config import load_config
    depot = tuple(load_config().start)
    out = []
    for p in parcels:
        origin = tuple(p["origin"])
        dest = tuple(p["destination"])
        out.append(api.cost(depot, origin) + api.cost(origin, dest))
    return out


def greedy_split(costs, vehicles):
    """Greedy: largest parcels first, each to the least-loaded vehicle."""
    loads = [0.0] * vehicles
    assign = {}
    for i in sorted(range(len(costs)), key=lambda i: -costs[i]):
        v = min(range(vehicles), key=lambda k: (loads[k], k))
        assign[i] = v
        loads[v] += costs[i]
    return assign


def loads_of(assign, costs, vehicles):
    loads = [0.0] * vehicles
    for i, v in assign.items():
        loads[v] += costs[i]
    return loads


def objective(loads):
    return (max(loads), sum(x * x for x in loads))


def local_swap(assign, costs, vehicles):
    """Repeat: exchange two parcels in different vehicles while the objective improves."""
    improved = True
    while improved:
        improved = False
        best = objective(loads_of(assign, costs, vehicles))
        for i in range(len(costs)):
            for j in range(i + 1, len(costs)):
                vi, vj = assign[i], assign[j]
                if vi == vj:
                    continue
                assign[i], assign[j] = vj, vi
                trial = objective(loads_of(assign, costs, vehicles))
                if trial < best:
                    best = trial
                    improved = True
                else:
                    assign[i], assign[j] = vi, vj
    return assign


def served_within(assign, costs, vehicles, limit):
    """Cheapest-first fill of each vehicle up to the limit. Returns the number of parcels served."""
    served = 0
    for v in range(vehicles):
        mine = sorted((costs[i] for i, vv in assign.items() if vv == v))
        total = 0.0
        for c in mine:
            if total + c > limit:
                break
            total += c
            served += 1
    return served


def main():
    daily = load_daily()
    vehicles = len(daily["capabilities"])
    horizon_units = daily["horizon"] * SLOT_LENGTH
    parcels = json.loads(PARCELS_PATH.read_text(encoding="utf-8"))["parcel_list"]

    t0 = time.perf_counter()
    costs = standalone_costs(parcels)
    t_cost = time.perf_counter() - t0
    total = sum(costs)

    assign = local_swap(greedy_split(costs, vehicles), costs, vehicles)
    loads = loads_of(assign, costs, vehicles)
    capacity_total = vehicles * horizon_units
    within = served_within(assign, costs, vehicles, horizon_units)
    all_fit = max(loads) <= horizon_units

    lines = [stamp(), "",
             "Per-parcel cost = OEL planner cost depot -> origin plus origin -> destination (semester/api.py, fuel reserve 0). "
             f"Split: greedy (largest first, least-loaded vehicle) then pairwise local swap, objective (max load, sum of squares). "
             f"Horizon: {vehicles} vehicles x {daily['horizon']} slots x {SLOT_LENGTH} = {capacity_total} units in total, "
             f"{horizon_units} per vehicle.", "",
             "| quantity | value |", "|---|---|",
             f"| sum of the 43 per-parcel trips (no sharing) | {total:.1f} |",
             f"| capacity, all vehicles | {capacity_total} |",
             f"| ratio: sum of trips / capacity | {total / capacity_total:.3f} |",
             f"| best split: largest vehicle load | {max(loads):.1f} |",
             f"| best split: vehicle loads | {', '.join(f'{x:.1f}' for x in loads)} |",
             f"| best split: parcels served within {horizon_units} per vehicle | {within} of 43 |",
             f"| all 43 fit the best split | {'yes' if all_fit else 'no'} |", "",
             stamp()]
    text = "\n".join(lines) + "\n"
    TABLE_PATH.parent.mkdir(parents=True, exist_ok=True)
    TABLE_PATH.write_text(text, encoding="utf-8")

    print(stamp())
    print(f"OEL cost calls: {2 * len(parcels)} in {t_cost:.1f} s")
    print(f"minimum total travel (sum of the 43 per-parcel trips): {total:.1f}")
    print(f"capacity: {vehicles} vehicles x {horizon_units} = {capacity_total}")
    print(f"ratio (travel / capacity): {total / capacity_total:.3f}")
    print(f"best split loads: {', '.join(f'{x:.1f}' for x in loads)}  (largest {max(loads):.1f})")
    print(f"parcels served within {horizon_units} per vehicle by the best split: {within} of 43")
    print(stamp())
    print("saved:", TABLE_PATH)


if __name__ == "__main__":
    main()
