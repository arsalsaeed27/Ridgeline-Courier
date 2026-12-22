"""Rejection sampling written from scratch (semester Task 3, part 2). No pgmpy inference is used here.

Method: ancestral sampling from the counted conditional probability tables (roots first, then
congestion, then delay). Each sample is kept only if it matches the evidence; the estimate is the
fraction of kept samples in which the target is yes. The same seed is used for both sample sizes.

Run:  venv\\Scripts\\python.exe -m semester.risk.rejection
Writes semester/report/tables/bn_inference.md (stamped).
"""
from __future__ import annotations

from pathlib import Path

import numpy as np

from oel.stamp import stamp
from semester.risk.exact import QUERIES, default_model, exact
from semester.risk.network import count_tables
from semester.risk.simulator import bn_seed, sample

ROOT = Path(__file__).resolve().parents[2]
TABLES_PATH = ROOT / "semester" / "report" / "tables" / "bn_inference.md"
SIZES = (1_000, 100_000)


def ancestral_sample(tables, n, rng):
    """Draw n full samples from the counted tables, parents before children.

    The parent-configuration index follows the order used in network.py (first parent varies slowest):
    congestion uses 2*weather + rush_hour; delay uses 4*congestion + 2*vehicle_condition + driver_fatigue.

    @param tables: counted tables from network.count_tables
    @param n: number of samples
    @param rng: numpy random generator
    @return dict node -> array of 0/1 values of length n
    """
    s = {}
    for root in ("weather", "rush_hour", "vehicle_condition", "driver_fatigue"):
        p = float(tables[root]["P_yes"].iloc[0])
        s[root] = (rng.random(n) < p).astype(int)
    p_cong = np.asarray(tables["congestion"]["P_yes"], dtype=float)
    idx = 2 * s["weather"] + s["rush_hour"]
    s["congestion"] = (rng.random(n) < p_cong[idx]).astype(int)
    p_delay = np.asarray(tables["delay"]["P_yes"], dtype=float)
    idx = 4 * s["congestion"] + 2 * s["vehicle_condition"] + s["driver_fatigue"]
    s["delay"] = (rng.random(n) < p_delay[idx]).astype(int)
    return s


def reject_estimate(tables, target, evidence, n, seed):
    """Estimate P(target = yes | evidence) by keeping only the samples that match the evidence.

    @param tables: counted tables
    @param target: node name
    @param evidence: dict node -> 0/1
    @param n: number of proposed samples
    @param seed: integer seed
    @return (estimate, number of kept samples)
    """
    rng = np.random.default_rng(seed)
    draws = ancestral_sample(tables, n, rng)
    keep = np.ones(n, dtype=bool)
    for node, value in evidence.items():
        keep &= draws[node] == value
    kept = int(keep.sum())
    if kept == 0:
        return float("nan"), 0
    return float(draws[target][keep].mean()), kept


def run_all(tables, seed):
    """Run every query at both sample sizes. Returns a list of result dicts."""
    model = default_model()
    rows = []
    for label, (target, evidence) in QUERIES.items():
        truth = exact(model, target, evidence)
        row = {"query": label, "target": target, "evidence": evidence, "exact": truth}
        for n in SIZES:
            est, kept = reject_estimate(tables, target, evidence, n, seed)
            row[f"est_{n}"] = est
            row[f"kept_{n}"] = kept
            row[f"err_{n}"] = abs(est - truth) if est == est else float("nan")
        rows.append(row)
    return rows


def markdown(rows, seed):
    """Render the comparison table as Markdown, stamped at the top and bottom."""
    ev_text = lambda ev: ", ".join(f"{k}={'yes' if v else 'no'}" for k, v in ev.items())  # noqa: E731
    lines = [stamp(), "", f"Rejection sampling from the counted tables, seed {seed}. Exact values from pgmpy "
             "VariableElimination on the same model.", "",
             "| query | P(target=yes given evidence) | exact | estimate n=1,000 | kept | abs error | "
             "estimate n=100,000 | kept | abs error |",
             "|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        lines.append(f"| {r['query']} | {r['target']} given {ev_text(r['evidence'])} | {r['exact']:.4f} | "
                     f"{r['est_1000']:.4f} | {r['kept_1000']} | {r['err_1000']:.4f} | "
                     f"{r['est_100000']:.4f} | {r['kept_100000']} | {r['err_100000']:.4f} |")
    lines += ["", stamp()]
    return "\n".join(lines) + "\n"


def main():
    """Run the comparison, print it and save the stamped table."""
    seed = bn_seed()
    tables = count_tables(sample())
    rows = run_all(tables, seed)
    text = markdown(rows, seed)
    TABLES_PATH.parent.mkdir(parents=True, exist_ok=True)
    TABLES_PATH.write_text(text, encoding="utf-8")
    print(text)
    print("saved:", TABLES_PATH)


if __name__ == "__main__":
    main()
