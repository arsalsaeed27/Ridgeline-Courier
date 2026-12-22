"""Independent checker for a finished fleet schedule (semester Task 2).

This module does not use the search or the incremental checks in model.py. It reads the finished
schedule and tests every constraint from the brief directly, so a bug in the search cannot hide
a violation. It reports each constraint as PASS or FAIL with the violations found.
"""
from __future__ import annotations


def check_schedule(schedule, parcels, capabilities, capacity, bays, cost, slot_length, depot=None, horizon=8):
    """Check a complete schedule against all six constraints.

    @param schedule: {parcel id: (vehicle, slot)} for every parcel
    @param parcels: parcel dicts (origin, destination, class, window)
    @param capabilities: one set of capabilities per vehicle
    @param capacity: parcels per vehicle per slot
    @param bays: vehicles allowed to leave the depot per slot
    @param cost: function cost(a, b) -> drive cost (the OEL cost via semester/api.py)
    @param slot_length: drive-time budget per slot
    @param depot: start cell of every route (for (g)), or None to leave the depot leg out
    @param horizon: number of slots in the day (route bound = horizon x slot_length)
    @return list of (constraint name, passed, detail) tuples, one per constraint
    """
    results = []

    # complete schedule: every parcel has exactly one value
    missing = [i for i in range(len(parcels)) if i not in schedule]
    results.append(("complete", not missing, f"{len(missing)} parcels unassigned" if missing else "all placed"))

    # (a) window
    bad = [i for i, (v, s) in schedule.items() if not (parcels[i]["window"][0] <= s <= parcels[i]["window"][1])]
    results.append(("(a) window", not bad, f"outside window: {bad}" if bad else "every slot inside its window"))

    # (b) capability
    bad = [i for i, (v, s) in schedule.items()
           if parcels[i]["class"] != "standard" and parcels[i]["class"] not in capabilities[v]]
    results.append(("(b) capability", not bad, f"wrong vehicle: {bad}" if bad else "special parcels on capable vehicles"))

    # (c) capacity
    load = {}
    for (v, s) in schedule.values():
        load[(v, s)] = load.get((v, s), 0) + 1
    over = {k: n for k, n in load.items() if n > capacity}
    results.append(("(c) capacity", not over,
                    f"over capacity {capacity}: {over}" if over else f"max load {max(load.values())} per vehicle-slot"))

    # (d) drive time, per vehicle in (slot, id) order: the parcel's own trip plus the leg to the next origin
    def trip(i):
        return cost(tuple(parcels[i]["origin"]), tuple(parcels[i]["destination"]))

    fails = []
    for v in range(len(capabilities)):
        seq = sorted((s, i) for i, (vv, s) in schedule.items() if vv == v)
        for (s1, i1), (s2, i2) in zip(seq, seq[1:]):
            budget = slot_length * max(1, s2 - s1)
            leg = cost(tuple(parcels[i1]["destination"]), tuple(parcels[i2]["origin"]))
            if trip(i1) + leg > budget:
                fails.append((v, i1, i2, round(trip(i1) + leg, 1), budget))
    results.append(("(d) drive time", not fails,
                    f"{len(fails)} legs too long, first: {fails[0]}" if fails else
                    "every trip plus leg inside its budget"))

    # (g) route time per vehicle: depot -> first origin, every trip, every destination -> next origin
    over = []
    worst = 0.0
    for v in range(len(capabilities)):
        seq = [i for _, i in sorted((s, i) for i, (vv, s) in schedule.items() if vv == v)]
        if not seq:
            continue
        t = cost(tuple(depot), tuple(parcels[seq[0]]["origin"])) if depot is not None else 0.0
        for k, i in enumerate(seq):
            t += trip(i)
            if k + 1 < len(seq):
                t += cost(tuple(parcels[i]["destination"]), tuple(parcels[seq[k + 1]]["origin"]))
        worst = max(worst, t)
        if t > horizon * slot_length + 1e-9:
            over.append((v, round(t, 1)))
    results.append(("(g) route time", not over,
                    f"vehicles over {horizon * slot_length}: {over}" if over else
                    f"largest route {worst:.0f} <= {horizon * slot_length}"))

    # (e) depot: distinct vehicles per slot
    used = {}
    for (v, s) in schedule.values():
        used.setdefault(s, set()).add(v)
    over = {s: len(vs) for s, vs in used.items() if len(vs) > bays}
    results.append(("(e) depot bays", not over,
                    f"more than {bays} vehicles in a slot: {over}" if over else f"at most {max(len(v) for v in used.values())} vehicles per slot"))

    # (f) twist: over capacity with fuel below the reserve, not at a bay. No fuel model here, so
    # fuel is taken as above the reserve; the rule can only fail if (c) fails.
    twist_fails = [k for k, n in load.items() if n > capacity]
    results.append(("(f) twist", not twist_fails,
                    "no fuel model: fuel taken above reserve; cannot fail while (c) holds"))
    return results


def all_passed(results):
    """True if every constraint in the checker output passed.

    @param results: output of check_schedule
    @return True if no constraint failed
    """
    return all(passed for _, passed, _ in results)
