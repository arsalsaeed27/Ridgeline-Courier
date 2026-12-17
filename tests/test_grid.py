"""Part A: the NumPy cost map and the Python-loop version must agree exactly."""
import numpy as np
import pytest

from oel.config import load_config
from oel.world.grid import build_cost_map, build_cost_map_loop


@pytest.fixture(scope="module")
def cfg():
    return load_config()


def test_loop_and_numpy_agree_on_our_map(cfg):
    assert np.array_equal(build_cost_map(cfg.grid, cfg.terrain_cost),
                          build_cost_map_loop(cfg.grid, cfg.terrain_cost))


def test_loop_and_numpy_agree_on_seeded_random_grids(cfg):
    rng = np.random.default_rng(12345)                 # seeded, as every random draw in the project
    for _ in range(5):
        grid = rng.integers(-1, 4, size=(30, 30))
        assert np.array_equal(build_cost_map(grid, cfg.terrain_cost),
                              build_cost_map_loop(grid, cfg.terrain_cost))


def test_blocked_cells_are_infinite_and_terrain_costs_are_right(cfg):
    fast = build_cost_map(cfg.grid, cfg.terrain_cost)
    assert np.all(np.isinf(fast[cfg.grid == -1]))
    for code, terrain in enumerate(["road", "grass", "mud", "ford"]):
        assert np.all(fast[cfg.grid == code] == cfg.terrain_cost[terrain])


def test_benchmark_outputs_are_identical():
    from oel.experiments.part_a import SIZES, benchmark
    df = benchmark(load_config())
    assert len(df) == len(SIZES) and df.identical_output.all()
