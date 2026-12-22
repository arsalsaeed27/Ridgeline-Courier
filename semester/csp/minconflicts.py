"""Min-conflicts local search for the fleet CSP (semester Task 2, stress instance).

Idea: start from a complete but possibly broken schedule, then repeat:
  1. pick a parcel that is involved in a violation (seeded random choice);
  2. move it to the (vehicle, slot) value that leaves the fewest violations in the whole schedule
     (ties broken by a seeded random choice);
  3. stop when there are no violations, or when the step limit is reached.

Constraints: (a) and (b) are built into the domains (every value is inside the window and to a
capable vehicle), so the search never breaks them. The search counts violations of (c) capacity,
(d) drive time and (e) depot bays. Rule (f) is as written in model.py and cannot fail without a
fuel model, so it is not counted. Slot length, bays and capacity are the same as the daily run.
"""
from __future__ import annotations

import time

import numpy as np


def violations(prob, assign):
    """Count the violations in a complete assignment.

    A capacity violation counts each parcel over the limit in a vehicle-slot. A depot violation counts
    each vehicle over the bay limit in a slot. A drive violation counts each leg that is too long.

    @param prob: the Problem
    @param assign: complete assignment {parcel id: (vehicle, slot)}
    @return (total violations, sorted list of parcels involved in some violation)
    """
    total = 0
    involved = set()

    # (c) capacity: parcels over the limit in each vehicle-slot
    load = {}
    for i, value in assign.items():
        load.setdefault(value, []).append(i)
    for value, members in load.items():
        excess = len(members) - prob.capacity
        if excess > 0:
            total += excess
            involved.update(members)

    # (e) depot: vehicles over the bay limit in each slot
    vehicles_in_slot = {}
    for (v, slot) in assign.values():
        vehicles_in_slot.setdefault(slot, set()).add(v)
    for slot, vs in vehicles_in_slot.items():
        excess = len(vs) - prob.bays
        if excess > 0:
            total += excess
            involved.update(i for i, (_, s) in assign.items() if s == slot)

    # (d) drive: each parcel's trip plus the leg to the next origin must fit the budget (ordered by slot, then id)
    # (g) route: each vehicle's total route time must fit the horizon; one violation per overlong route
    per_vehicle = {}
    for i, (v, slot) in assign.items():
        per_vehicle.setdefault(v, []).append((slot, i))
    for v, seq in per_vehicle.items():
        seq.sort()
        for (s1, i1), (s2, i2) in zip(seq, seq[1:]):
            budget = prob.slot_length * max(1, s2 - s1)
            if prob.trip(i1) + prob.leg_cost(i1, i2) > budget:
                total += 1
                involved.update((i1, i2))
        route = prob.route_time([i for _, i in seq])
        if route > prob.route_limit + 1e-9:
            total += 1
            involved.update(i for _, i in seq)

    return total, sorted(involved)


def solve(prob, seed, max_steps=5000):
    """Run min-conflicts from a seeded random start.

    @param prob: the Problem
    @param seed: integer seed for the start and every random tie-break
    @param max_steps: step limit; the search stops there even if violations remain
    @return (schedule or None, stats dict with steps, start_conflicts, final_conflicts, runtime_s, solved)
    """
    rng = np.random.default_rng(seed)
    start = time.perf_counter()
    domains = {i: prob.domain(i) for i in range(prob.n)}
    # random complete start: each parcel takes a random value from its own domain
    assign = {i: domains[i][int(rng.integers(len(domains[i])))] for i in range(prob.n)}
    total, involved = violations(prob, assign)
    start_conflicts = total
    steps = 0

    while total > 0 and steps < max_steps:
        steps += 1
        # 1. pick a conflicted parcel at random
        i = involved[int(rng.integers(len(involved)))]
        # 2. try every value in its domain; keep the ones that leave the fewest violations
        best, best_values = None, []
        for value in domains[i]:
            trial = dict(assign)
            trial[i] = value
            count, _ = violations(prob, trial)
            if best is None or count < best:
                best, best_values = count, [value]
            elif count == best:
                best_values.append(value)
        # 3. move to one of the best values (seeded random tie-break)
        assign[i] = best_values[int(rng.integers(len(best_values)))]
        total, involved = violations(prob, assign)

    stats = {
        "steps": steps,
        "start_conflicts": start_conflicts,
        "final_conflicts": total,
        "runtime_s": time.perf_counter() - start,
        "solved": total == 0,
    }
    return (dict(assign) if total == 0 else None), stats
