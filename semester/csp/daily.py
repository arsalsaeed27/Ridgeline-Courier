"""Solve the daily fleet instance and check the schedule (semester Task 2; Task 4 part 1c).

Constraint (d) includes each parcel's own origin -> destination trip, and constraint (g) bounds each vehicle's
route time at horizon x slot length (800). If the CSP cannot place all 43 parcels, this module schedules the
largest subset it finds (greedy: cheapest standalone trip first, keep a parcel only if the CSP is still
solvable with it) and lists every unscheduled parcel with its reason.

Run:  venv\\Scripts\\python.exe -m semester.csp.daily
"""
from __future__ import annotations

import time

from oel.config import load_config
from oel.stamp import stamp
from semester import api
from semester.csp.backtrack import solve
from semester.csp.checker import all_passed, check_schedule
from semester.csp.model import SLOT_LENGTH, Problem, load_daily

SUBSET_MAX_TRIES = 3000     # search budget for each CSP solve in the subset greedy


def build_cost_table(parcels, cost, depot=None):
    """Fill the drive-cost cache for every pair the constraints can use.

    Pairs: destination -> next origin (constraint d), origin -> own destination (the trip), and
    depot -> origin (constraint g). Each is computed once through the OEL cost function.

    @param parcels: parcel dicts
    @param cost: the OEL cost function
    @param depot: start cell of the routes, or None
    @return (memoised cost function, number of OEL calls, seconds taken)
    """
    memo = {}
    start = time.perf_counter()
    for a in parcels:
        origin, dest = tuple(a["origin"]), tuple(a["destination"])
        memo[(origin, dest)] = cost(origin, dest)
        if depot is not None:
            memo[(tuple(depot), origin)] = cost(tuple(depot), origin)
        for b in parcels:
            if a["id"] != b["id"]:
                key = (dest, tuple(b["origin"]))
                if key not in memo:
                    memo[key] = cost(*key)
    elapsed = time.perf_counter() - start

    def memo_cost(a, b):
        """Look up the cached OEL cost from a to b."""
        return memo[(tuple(a), tuple(b))]
    return memo_cost, len(memo), elapsed


def standalone_costs(parcels, memo_cost, depot):
    """Each parcel's own depot -> origin -> destination cost (used to order the greedy)."""
    return [memo_cost(tuple(depot), tuple(p["origin"])) + memo_cost(tuple(p["origin"]), tuple(p["destination"]))
            for p in parcels]


def largest_subset(parcels, daily, cost, depot, standalone, vehicles=None, max_tries=SUBSET_MAX_TRIES):
    """Greedy largest subset that the CSP can still schedule, cheapest standalone trip first.

    @param standalone: standalone trip costs, one per parcel
    @param vehicles: vehicle indices allowed (None = all); used by the simulator's reschedule
    @param max_tries: search budget for each CSP solve
    @return (schedule {parcel index: (vehicle, slot)}, reasons {parcel index: text} for the rejected parcels,
             number of CSP solves)
    """
    caps = daily["capabilities"]
    order = sorted(range(len(parcels)), key=lambda i: standalone[i])
    accepted, schedule, reasons, solves = [], {}, {}, 0
    for i in order:
        trial = sorted(accepted + [i])      # sub-problem ids follow the original parcel order, so the
        sub = []                            # (slot, id) tie-break in the CSP matches the checker's
        for pos, k in enumerate(trial):
            p = dict(parcels[k])
            p["id"] = pos
            sub.append(p)
        prob = Problem(sub, caps, daily["capacity"], daily["bays"], daily["horizon"], cost, SLOT_LENGTH,
                       depot=depot)
        if vehicles is not None:
            prob.vehicles = list(vehicles)
        sol, stats = solve(prob, max_tries=max_tries)
        solves += 1
        if sol is not None:
            accepted = trial
            schedule = {trial[pos]: sol[pos] for pos in range(len(trial))}
        else:
            reasons[i] = ("search budget reached (no schedule found within the budget)"
                          if stats["budget_exceeded"] else
                          "no feasible placement together with the parcels already accepted")
    return schedule, reasons, solves


def main():
    """Solve the subset, print the schedule, the unscheduled parcels with reasons, and the checker results."""
    daily = load_daily()
    parcels = daily["parcels"]
    depot = tuple(load_config().start)
    print(stamp())
    print(f"choices: slot length {SLOT_LENGTH}; depot limit = charging_bays = {daily['bays']}; "
          f"(d) includes each parcel's own trip; (g) route time per vehicle <= {daily['horizon'] * SLOT_LENGTH}; "
          "rule (f) as written (cannot fail without a fuel model)")

    cost, calls, table_s = build_cost_table(parcels, api.cost, depot)
    print(f"drive-cost table: {calls} OEL cost calls in {table_s:.1f} s (not part of solve runtime)")
    standalone = standalone_costs(parcels, cost, depot)
    capacity_total = len(daily["capabilities"]) * daily["horizon"] * SLOT_LENGTH
    print(f"standalone trips (depot -> origin -> destination): total {sum(standalone):.1f} "
          f"vs capacity {capacity_total} (5 vehicles x 800)")

    t0 = time.perf_counter()
    schedule, reasons, solves = largest_subset(parcels, daily, cost, depot, standalone)
    runtime = time.perf_counter() - t0
    print(f"scheduled {len(schedule)} of {len(parcels)} parcels; CSP solves {solves}; runtime {runtime:.2f} s")

    if reasons:
        print(f"\nunscheduled parcels ({len(reasons)}):")
        for i in sorted(reasons):
            print(f"  parcel {i:>2}: {reasons[i]}")

    print("\nschedule (vehicle: slot -> parcels), with route time:")
    for v in range(len(daily["capabilities"])):
        mine = sorted(((s, i) for i, (vv, s) in schedule.items() if vv == v))
        seq = [i for _, i in mine]
        route = 0.0
        if seq:
            prob_r = Problem(parcels, daily["capabilities"], daily["capacity"], daily["bays"], daily["horizon"],
                             cost, SLOT_LENGTH, depot=depot)
            route = prob_r.route_time(seq)
        by_slot = {}
        for s, i in mine:
            by_slot.setdefault(s, []).append(i)
        line = "  ".join(f"s{s}:{ids}" for s, ids in sorted(by_slot.items()))
        print(f"  vehicle {v} ({sorted(daily['capabilities'][v])}): {line or 'unused'}  "
              f"[route time {route:.0f} / {daily['horizon'] * SLOT_LENGTH}]")

    pids = sorted(schedule)
    sub_parcels = [parcels[pid] for pid in pids]
    sub_sched = {pos: schedule[pid] for pos, pid in enumerate(pids)}
    results = check_schedule(sub_sched, sub_parcels, daily["capabilities"], daily["capacity"], daily["bays"],
                             cost, SLOT_LENGTH, depot=depot, horizon=daily["horizon"])
    print("\nchecker (on the scheduled parcels):")
    for name, passed, detail in results:
        print(f"  {name:<16} {'PASS' if passed else 'FAIL'}  {detail}")
    print("all constraints passed:", all_passed(results))
    print(stamp())
    return 0 if all_passed(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
