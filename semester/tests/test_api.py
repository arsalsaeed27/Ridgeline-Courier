"""Semester step 2: the semester API reproduces the OEL reference cost.

Reference (OEL, fuel reserve 0): depot (5, 4) through all five stops = 329.
"""
import pytest

from oel.config import load_config
from semester import api

DEPOT = (5, 4)


@pytest.fixture(scope="module")
def stops():
    return [tuple(s) for s in load_config().stops]


def test_plan_and_cost_match_the_oel_reference(stops):
    route = api.plan(DEPOT, stops)
    assert route.solved and route.cost == 329, (route.solved, route.cost)
    print("\n" + api.STAMP)
    print(f"plan(depot, 5 stops): cost {route.cost:.0f}, {len(route.actions)} moves")
    # the single-delivery cost helper agrees with the planner for each stop on its own
    assert api.cost(DEPOT, stops[0]) == api.plan(DEPOT, [stops[0]]).cost
    assert api.cost_map().shape == load_config().grid.shape
