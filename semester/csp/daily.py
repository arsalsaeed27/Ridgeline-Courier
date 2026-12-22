"""Solve the daily fleet instance and check the schedule (semester Task 2).

Run:  venv\\Scripts\\python.exe -m semester.csp.daily
"""
from __future__ import annotations

import time

from oel.stamp import stamp
from semester import api
from semester.csp.backtrack import solve
from semester.csp.checker import all_passed, check_schedule
from semester.csp.model import SLOT_LENGTH, Problem, load_daily


def build_cost_table(parcels, cost):
    """Fill the drive-cost cache for every destination-to-origin pair the search may need.

    @param parcels: parcel dicts
    @param cost: the OEL cost function
    @return (memoised cost function, number of OEL calls, seconds taken)
    """
    memo = {}
    start = time.perf_counter()
    for a in parcels:
        for b in parcels:
            if a["id"] != b["id"]:
                key = (tuple(a["destination"]), tuple(b["origin"]))
                if key not in memo:
                    memo[key] = cost(*key)
    elapsed = time.perf_counter() - start

    def memo_cost(a, b):
        """Look up the cached OEL cost from a to b."""
        return memo[(tuple(a), tuple(b))]
    return memo_cost, len(memo), elapsed


def main():
    """Load the daily instance, solve it, check it and print the results."""
    daily = load_daily()
    parcels = daily["parcels"]
    print(stamp())
    print("Fleet CSP, daily instance (43 parcels)")
    print(f"choices: slot length {SLOT_LENGTH} cost units; depot limit = charging_bays = {daily['bays']} "
          f"(a vehicle uses the depot in a slot when it carries a parcel then); "
          f"twist rule (f): over-capacity while fuel below reserve, unless at a bay; no fuel model, so it cannot fail while (c) holds")

    cost, calls, table_s = build_cost_table(parcels, api.cost)
    print(f"drive-cost table: {calls} OEL cost calls in {table_s:.1f} s (not part of solve runtime)")

    prob = Problem(parcels, daily["capabilities"], daily["capacity"], daily["bays"],
                   daily["horizon"], cost, SLOT_LENGTH)
    schedule, stats = solve(prob)
    print(f"solved: {schedule is not None}")
    print(f"assignments tried: {stats['assignments_tried']}, backtracks: {stats['backtracks']}, "
          f"runtime: {stats['runtime_s']:.3f} s")
    if schedule is None:
        print("no schedule found; checker not run")
        return 1

    print("\nschedule (vehicle: slot -> parcels):")
    for v in range(len(daily["capabilities"])):
        by_slot = {}
        for i, (vv, s) in sorted(schedule.items(), key=lambda kv: (kv[1][1], kv[0])):
            if vv == v:
                by_slot.setdefault(s, []).append(i)
        line = "  ".join(f"s{s}:{ids}" for s, ids in sorted(by_slot.items()))
        print(f"  vehicle {v} ({sorted(daily['capabilities'][v])}): {line or 'unused'}")

    results = check_schedule(schedule, parcels, daily["capabilities"], daily["capacity"],
                             daily["bays"], cost, SLOT_LENGTH)
    print("\nchecker:")
    for name, passed, detail in results:
        print(f"  {name:<16} {'PASS' if passed else 'FAIL'}  {detail}")
    print("all constraints passed:", all_passed(results))
    return 0 if all_passed(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
