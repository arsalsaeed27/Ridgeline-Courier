"""Exact inference with pgmpy VariableElimination on the counted network (semester Task 3, part 2).

Only pgmpy does the inference here; the model is the one built in network.py from the counted tables.
Run:  venv\\Scripts\\python.exe -m semester.risk.exact
"""
from __future__ import annotations

from pgmpy.inference import VariableElimination

from oel.stamp import stamp
from semester.risk.network import build_model, count_tables
from semester.risk.simulator import bn_seed, sample

QUERIES = {
    "Q1": ("delay", {"weather": 1, "rush_hour": 1}),
    "Q2": ("congestion", {"delay": 1}),
    "Q2 + vehicle_condition=yes": ("congestion", {"delay": 1, "vehicle_condition": 1}),
    "Q3": ("delay", {"congestion": 0, "vehicle_condition": 1, "driver_fatigue": 0}),
}


def default_model():
    """The counted network, built from the 2,000 seeded samples (same as build.py)."""
    return build_model(count_tables(sample()))


def exact(model, target, evidence=None):
    """P(target = yes | evidence) by variable elimination, using pgmpy.

    @param model: a pgmpy network
    @param target: node name
    @param evidence: dict node -> 0/1, or None
    @return probability that the target is 1 (yes)
    """
    result = VariableElimination(model).query(variables=[target], evidence=evidence or {}, show_progress=False)
    return float(result.values[1])


def main():
    """Print the three exact answers, including the explaining-away comparison."""
    model = default_model()
    print(stamp())
    print(f"seed {bn_seed()}; pgmpy VariableElimination; counted tables from 2,000 samples")
    for label, (target, evidence) in QUERIES.items():
        p = exact(model, target, evidence)
        ev = ", ".join(f"{k}={'yes' if v else 'no'}" for k, v in evidence.items())
        print(f"{label}: P({target}=yes | {ev}) = {p:.4f}")
    base = exact(model, "congestion", {"delay": 1})
    explained = exact(model, "congestion", {"delay": 1, "vehicle_condition": 1})
    print(f"explaining away: P(congestion=yes | delay=yes) = {base:.4f} without vehicle_condition evidence, "
          f"{explained:.4f} with vehicle_condition=yes ({'drops' if explained < base else 'does not drop'})")
    print(stamp())


if __name__ == "__main__":
    main()
