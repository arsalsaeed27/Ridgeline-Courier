"""Semester Task 3, part 2 tests: exact answers, rejection sampling accuracy, and risk-aware costs."""
import numpy as np

from oel.config import load_config
from oel.world.grid import build_cost_map
from semester.risk.exact import default_model, exact
from semester.risk.network import count_tables
from semester.risk.rejection import run_all
from semester.risk.riskcost import path_cost, points, risk_cost_map, ucs
from semester.risk.simulator import bn_seed, sample


def test_exact_answer_matches_hand_computed_value():
    """P(delay=yes | congestion=no, vehicle_condition=yes, driver_fatigue=no) by hand.

    The delay table row (congestion 0, worn 1, fatigued 0) was counted as n_yes yes out of n_total.
    With no other causes of delay in the network, exact inference returns that row's smoothed value
    (n_yes + 1) / (n_total + 2), which is computed here directly from the counts.
    """
    tables = count_tables(sample())
    from semester.risk.network import parent_configs
    row = tables["delay"].iloc[parent_configs("delay").index((0, 1, 0))]
    hand = (row["n_yes"] + 1) / (row["n_total"] + 2)
    got = exact(default_model(), "delay", {"congestion": 0, "vehicle_condition": 1, "driver_fatigue": 0})
    assert abs(got - hand) < 1e-9
    assert abs(got - 0.192) < 5e-4          # the printed value in bn_inference.md


def test_rejection_at_100000_is_within_0_01_of_exact():
    rows = run_all(count_tables(sample()), bn_seed())
    for r in rows:
        assert r["err_100000"] < 0.01, (r["query"], r["err_100000"])


def test_risk_aware_cost_is_never_lower_than_plain_cost():
    cfg = load_config()
    grid = np.asarray(cfg.grid)
    plain = build_cost_map(cfg.grid, cfg.terrain_cost)
    pts = points()
    for factor in (1.0, 1.1, 1.3):          # every factor is >= 1, since lambda and P(delay) are >= 0
        risky = risk_cost_map(plain, grid, factor)
        for a in pts[:3]:
            for b in pts[3:]:
                _, route = ucs(plain, a, b)
                assert path_cost(risky, route) >= path_cost(plain, route) - 1e-9


def test_planner_risk_route_is_never_dearer_than_plain_route_under_risk_map():
    """The OEL planner's risk-aware route is optimal under the risk map, so its risk-map cost is never higher
    than the plain route's cost under the same risk map. (The reverse inequality would be wrong.)
    Also: a risk-aware route is never cheaper under the risk map than under the plain map."""
    from semester import api
    from semester.risk.riskcost import planner_route, risk_terrain
    pts = points()
    depot = pts[0]
    for slot_factor in (1.0966, 1.2755):             # slot 0 and slot 5 factors from the output
        terrain = risk_terrain(slot_factor)
        for stop in pts[1:]:
            plain_route = planner_route(depot, stop, 1.0)
            risk_route = planner_route(depot, stop, slot_factor)
            plain_under_risk = api.route_cost(depot, [stop], plain_route, terrain_cost=terrain)
            risk_under_risk = api.route_cost(depot, [stop], risk_route, terrain_cost=terrain)
            assert risk_under_risk <= plain_under_risk + 1e-6, (stop, slot_factor)
            assert api.route_cost(depot, [stop], risk_route, terrain_cost=terrain) >= \
                api.route_cost(depot, [stop], risk_route) - 1e-9
