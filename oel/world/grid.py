"""Part A: the grid as NumPy arrays.

Cell codes: -1 blocked, 0 road, 1 grass, 2 mud, 3 ford.
Both maps are built with a lookup table: make a small array where position k holds the value
for code k, then index it with the whole grid at once (NumPy does the loop in C).
Codes start at -1, so we shift by +1: lookup[0] is "blocked", lookup[1] is road, and so on.
"""
import numpy as np

from oel.config import TERRAINS

def build_cost_map_loop(grid: np.ndarray, terrain_costs: dict) -> np.ndarray:
    """The SAME cost map as build_cost_map, written the obvious way: a Python loop over every cell.
    Kept only for the Part A benchmark and as an independent check (tests/test_grid.py): the two
    must agree exactly. Slow on purpose: it shows what the vectorised version saves."""
    n_rows, n_cols = grid.shape
    out = np.empty((n_rows, n_cols), dtype=float)
    for r in range(n_rows):
        for c in range(n_cols):
            code = int(grid[r, c])
            out[r, c] = np.inf if code == -1 else terrain_costs[TERRAINS[code]]
    return out


def _lookup_map(grid: np.ndarray, value_per_terrain: dict) -> np.ndarray:
    """Return a float array the shape of `grid`; blocked cells get np.inf."""
    lookup = np.empty(len(TERRAINS) + 1, dtype=float)
    lookup[0] = np.inf                          # code -1 (blocked) -> index 0 -> impassable
    for code, terrain in enumerate(TERRAINS):   # road=0, grass=1, mud=2, ford=3
        lookup[code + 1] = value_per_terrain[terrain]
    return lookup[grid + 1]


def build_cost_map(grid: np.ndarray, terrain_costs: dict) -> np.ndarray:
    """Path cost of ENTERING each cell (road 1, grass 3, mud 5, ford 9; blocked inf)."""
    return _lookup_map(grid, terrain_costs)


def build_fuel_map(grid: np.ndarray, fuel_burn: dict) -> np.ndarray:
    """Base fuel burned ENTERING each cell (road 1, grass 1, mud 2, ford 3; blocked inf)."""
    return _lookup_map(grid, fuel_burn)
