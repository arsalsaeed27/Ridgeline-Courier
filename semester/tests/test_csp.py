"""Semester step: tests for the fleet CSP (constraints, backtracking, checker, daily schedule).

Tiny hand-made cases use a Manhattan stand-in for the drive cost, so they do not depend on the map.
The daily test uses the OEL cost through semester/api.py and is marked slow.
"""
import pytest

from oel.stamp import stamp
from semester import api
from semester.csp.backtrack import solve
from semester.csp.checker import all_passed, check_schedule
from semester.csp.model import (Problem, capable_ok, capacity_ok, consistent_with, depot_ok,
                                drive_ok, load_daily, twist_ok, window_ok)


def manhattan(a, b):
    """Stand-in drive cost: the Manhattan distance between two cells."""
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def parcel(i, origin, destination, cls="standard", window=(0, 7)):
    """Build one parcel dict for a hand-made case."""
    return {"id": i, "origin": list(origin), "destination": list(destination), "class": cls, "window": list(window)}


def make(parcels, caps=({"standard"}, {"standard"}), capacity=4, bays=2, horizon=8, slot_length=10):
    """Build a Problem for a tiny case, with the Manhattan stand-in cost."""
    return Problem(parcels, list(caps), capacity, bays, horizon, manhattan, slot_length)


# ---- one test per constraint ----

def test_a_window_rejects_a_slot_outside_the_window():
    prob = make([parcel(0, (0, 0), (0, 1), window=(2, 3))])
    assert not window_ok(prob, 0, 1)
    assert window_ok(prob, 0, 2) and window_ok(prob, 0, 3)
    assert not window_ok(prob, 0, 4)


def test_b_special_parcel_only_to_capable_vehicle():
    prob = make([parcel(0, (0, 0), (0, 1), cls="cold_chain")], caps=({"standard"}, {"standard", "cold_chain"}))
    assert not capable_ok(prob, 0, 0)     # vehicle 0 lacks cold_chain
    assert capable_ok(prob, 0, 1)
    assert capable_ok(make([parcel(0, (0, 0), (0, 1))]), 0, 0)   # standard goes anywhere


def test_c_capacity_is_per_vehicle_per_slot():
    parcels = [parcel(i, (0, 0), (0, 1)) for i in range(5)]
    prob = make(parcels, capacity=4)
    four = {i: (0, 0) for i in range(4)}
    assert capacity_ok(prob, {**four, 4: (0, 0)}, 0, 0) is False     # fifth parcel in v0 s0
    assert capacity_ok(prob, {**four, 4: (0, 1)}, 0, 1) is True      # different slot is fine
    assert capacity_ok(prob, {**four, 4: (1, 0)}, 1, 0) is True      # different vehicle is fine


def test_d_drive_time_budget_grows_with_slots():
    # parcel 0 ends at (0, 10); parcel 1 starts at (0, 0): the leg costs 10 by Manhattan distance
    parcels = [parcel(0, (0, 0), (0, 10)), parcel(1, (0, 0), (0, 1))]
    prob = make(parcels, slot_length=5)
    # same slot: budget is one slot = 5 < 10 -> fails
    assert drive_ok(prob, {0: (0, 0), 1: (0, 0)}, 0) is False
    # next slot: budget is 5 * 1 = 5 < 10 -> still fails
    assert drive_ok(prob, {0: (0, 0), 1: (0, 1)}, 0) is False
    # two slots later: budget 5 * 2 = 10 >= 10 -> passes
    assert drive_ok(prob, {0: (0, 0), 1: (0, 2)}, 0) is True


def test_e_depot_limit_counts_vehicles_not_parcels():
    prob = make([parcel(i, (0, 0), (0, 1)) for i in range(3)], bays=1)
    assert depot_ok(prob, {0: (0, 0), 1: (0, 0)}, 0) is True      # two parcels, one vehicle
    assert depot_ok(prob, {0: (0, 0), 1: (1, 0)}, 0) is False     # two vehicles in one bay-limited slot
    assert depot_ok(prob, {0: (0, 0), 1: (1, 1)}, 1) is True      # different slots are fine


def test_f_twist_rule_only_bites_over_capacity_with_low_fuel():
    prob = make([parcel(i, (0, 0), (0, 1)) for i in range(5)], capacity=4)
    over = {i: (0, 0) for i in range(5)}
    assert twist_ok(prob, over, 0, 0) is True                                   # no fuel info: passes
    assert twist_ok(prob, over, 0, 0, lambda v, s: True) is False               # over capacity, low fuel
    assert twist_ok(prob, {i: (0, 0) for i in range(4)}, 0, 0, lambda v, s: True) is True  # within capacity


def test_consistent_with_combines_the_constraints():
    prob = make([parcel(0, (0, 0), (0, 1), window=(0, 1)), parcel(1, (0, 0), (0, 1))], bays=1)
    assert consistent_with(prob, {}, 0, (0, 0)) is True
    assert consistent_with(prob, {}, 0, (0, 5)) is False                        # outside window
    assert consistent_with(prob, {0: (0, 0)}, 1, (1, 0)) is False               # depot bays full


# ---- backtracking ----

def test_backtracking_solves_a_case_that_needs_undoing():
    # Parcel 0 may use slot 0 or 1; parcels 1 and 2 must use slot 0 on vehicle 0 (capacity 2 there).
    # A naive first choice for parcel 0 (slot 0) blocks the others, so the search must undo it.
    parcels = [parcel(0, (0, 0), (0, 1), window=(0, 1)),
               parcel(1, (0, 0), (0, 1), window=(0, 0)),
               parcel(2, (0, 0), (0, 1), window=(0, 0))]
    prob = make(parcels, caps=({"standard"},), capacity=2, bays=1, horizon=2)
    schedule, stats = solve(prob)
    assert schedule is not None
    assert schedule[1] == (0, 0) and schedule[2] == (0, 0)
    assert schedule[0] == (0, 1)
    assert stats["assignments_tried"] >= 3


def test_backtracking_reports_an_infeasible_case():
    # two parcels that can only go in slot 0, one vehicle, capacity 1 -> impossible
    parcels = [parcel(0, (0, 0), (0, 1), window=(0, 0)), parcel(1, (0, 0), (0, 1), window=(0, 0))]
    prob = make(parcels, caps=({"standard"},), capacity=1, bays=1, horizon=2)
    schedule, stats = solve(prob)
    assert schedule is None
    assert stats["runtime_s"] >= 0


# ---- checker ----

def test_checker_flags_a_capacity_violation():
    parcels = [parcel(i, (0, 0), (0, 1)) for i in range(5)]
    bad = {i: (0, 0) for i in range(5)}                                        # five in one vehicle-slot
    results = check_schedule(bad, parcels, [{"standard"}], 4, 2, manhattan, 10)
    status = {name: passed for name, passed, _ in results}
    assert status["(c) capacity"] is False
    assert not all_passed(results)


@pytest.mark.slow
def test_daily_schedule_passes_the_checker():
    """The 43-parcel daily instance, solved and checked with the OEL cost through semester/api.py."""
    daily = load_daily()
    memo = {}

    def cost(a, b):
        """OEL cost from a to b, memoised for this test."""
        if (a, b) not in memo:
            memo[(a, b)] = api.cost(a, b)
        return memo[(a, b)]

    from semester.csp.model import SLOT_LENGTH
    prob = Problem(daily["parcels"], daily["capabilities"], daily["capacity"], daily["bays"],
                   daily["horizon"], cost, SLOT_LENGTH)
    schedule, _ = solve(prob)
    assert schedule is not None
    results = check_schedule(schedule, daily["parcels"], daily["capabilities"], daily["capacity"],
                             daily["bays"], cost, SLOT_LENGTH)
    print("\n" + stamp())
    for name, passed, detail in results:
        print(f"  {name:<16} {'PASS' if passed else 'FAIL'}  {detail}")
    assert all_passed(results)
