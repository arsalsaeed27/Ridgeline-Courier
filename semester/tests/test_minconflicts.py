"""Tests for the min-conflicts solver (semester Task 2): same feasibility answer as backtracking on small cases."""
from semester.csp.backtrack import solve as backtrack
from semester.csp.checker import all_passed, check_schedule
from semester.csp.minconflicts import solve as minconflicts
from semester.csp.model import Problem


def manhattan(a, b):
    """Stand-in drive cost: the Manhattan distance between two cells."""
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def parcel(i, origin, destination, cls="standard", window=(0, 3)):
    """Build one parcel dict for a hand-made case."""
    return {"id": i, "origin": list(origin), "destination": list(destination), "class": cls, "window": list(window)}


def small_feasible():
    """Six parcels, two vehicles, capacity 2, two bays, four slots. A valid schedule exists."""
    parcels = [parcel(i, (0, i), (0, i + 1), window=(i % 2, i % 2 + 2)) for i in range(6)]
    return Problem(parcels, [{"standard"}, {"standard", "fragile"}], capacity=2, bays=2,
                   horizon=4, cost=manhattan, slot_length=10)


def small_infeasible():
    """Three parcels that must all go in slot 0, one vehicle, capacity 2: no schedule exists."""
    parcels = [parcel(i, (0, 0), (0, 1), window=(0, 0)) for i in range(3)]
    return Problem(parcels, [{"standard"}], capacity=2, bays=1, horizon=2, cost=manhattan, slot_length=10)


def test_min_conflicts_solves_a_small_feasible_case_and_checker_passes():
    prob = small_feasible()
    schedule, stats = minconflicts(prob, seed=1, max_steps=2000)
    assert stats["solved"] and schedule is not None
    assert stats["final_conflicts"] == 0
    results = check_schedule(schedule, prob.parcels, prob.capabilities, prob.capacity, prob.bays,
                             manhattan, prob.slot_length)
    assert all_passed(results)


def test_min_conflicts_agrees_with_backtracking_on_feasibility():
    prob = small_feasible()
    bt_schedule, _ = backtrack(prob)
    mc_schedule, mc_stats = minconflicts(prob, seed=1, max_steps=2000)
    assert (bt_schedule is not None) == (mc_schedule is not None) == True


def test_both_methods_report_an_infeasible_case_as_unsolved():
    prob = small_infeasible()
    bt_schedule, _ = backtrack(prob)
    mc_schedule, mc_stats = minconflicts(prob, seed=1, max_steps=300)
    assert bt_schedule is None
    assert mc_schedule is None and not mc_stats["solved"]
    assert mc_stats["final_conflicts"] > 0


def test_min_conflicts_is_deterministic_for_a_fixed_seed():
    prob = small_feasible()
    a, sa = minconflicts(prob, seed=7, max_steps=2000)
    b, sb = minconflicts(prob, seed=7, max_steps=2000)
    assert a == b and sa["steps"] == sb["steps"]
