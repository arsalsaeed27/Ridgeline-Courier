"""Admissibility of h_ours on the risk map (semester Task 3, part 5).

For 200 random (start, goal) pairs of reachable cells, and for slot factors 1.0 (plain), 1.0966 and 1.2755,
compare h_ours at the start state with the true optimal cost from the OEL's true-cost method
(oel/experiments/heuristic_eval.py::_true_cost, pruned UCS). Counts overestimates and the largest overestimate.

Seed: BASE_SEED + 3000 from oel.config (the OEL uses +2000 for its admissibility check).
Run:  venv\\Scripts\\python.exe -m semester.risk.admissibility_risk
Writes semester/report/tables/admissibility_risk.md (stamped).
"""
from __future__ import annotations

import dataclasses
import math
from pathlib import Path

import numpy as np

from oel.config import BASE_SEED, load_config
from oel.experiments.heuristic_eval import _true_cost
from oel.search.heuristics import h_ours
from oel.stamp import stamp
from oel.world.problem import DeliveryProblem
from semester.csp.parcels import reachable_cells
from semester.risk.riskcost import risk_terrain

ROOT = Path(__file__).resolve().parents[2]
TABLE_PATH = ROOT / "semester" / "report" / "tables" / "admissibility_risk.md"
SEED = BASE_SEED + 3000
N_PAIRS = 200
FACTORS = {"plain (1.0)": 1.0, "slot 0 (1.0966)": 1.0966, "slot 5 (1.2755)": 1.2755}


def problem_for(terrain, start, goal):
    """OEL problem from start to a single goal, with the given terrain costs and fuel reserve 0 (as in api.py)."""
    cfg = dataclasses.replace(load_config(), terrain_cost=dict(terrain), start=tuple(start),
                              stops=[tuple(goal)], fuel_reserve=0)
    return DeliveryProblem(cfg)


def main():
    cfg = load_config()
    cells = reachable_cells(np.asarray(cfg.grid).tolist(), tuple(cfg.start))
    rng = np.random.default_rng(SEED)
    pairs = []
    while len(pairs) < N_PAIRS:
        i, j = rng.choice(len(cells), 2, replace=False)
        pairs.append((cells[i], cells[j]))

    results = {}
    for label, factor in FACTORS.items():
        terrain = risk_terrain(factor)
        over, largest, checked, infinite = 0, 0.0, 0, 0
        for start, goal in pairs:
            p = problem_for(terrain, start, goal)
            true = _true_cost(p, p.initial_state(), True)
            if math.isinf(true):
                infinite += 1
                continue
            h = h_ours(p.initial_state(), p)
            checked += 1
            if h > true + 1e-9:
                over += 1
                largest = max(largest, h - true)
        results[label] = (checked, infinite, over, largest)
        print(f"{label}: checked {checked}, unreachable {infinite}, overestimates {over}, largest {largest:.4f}")

    lines = [stamp(), "",
             f"200 random (start, goal) pairs of reachable cells, seed {SEED} (BASE_SEED + 3000). "
             "h_ours at the start state vs the OEL true optimal cost (pruned UCS, fuel reserve 0).", "",
             "| slot factor | pairs checked | unreachable | overestimates | largest overestimate |",
             "|---|---|---|---|---|"]
    for label, (checked, infinite, over, largest) in results.items():
        lines.append(f"| {label} | {checked} | {infinite} | {over} | {largest:.4f} |")
    lines += ["", stamp()]
    TABLE_PATH.parent.mkdir(parents=True, exist_ok=True)
    TABLE_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    print("saved:", TABLE_PATH)


if __name__ == "__main__":
    main()
