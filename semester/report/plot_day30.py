"""Figure for the report: 30-day means with 95% t-intervals (t = 2.045, 29 df) for on-time delivery and plain
route cost, C0, C1 and C2, from semester/data/day30_raw.csv. Reads data only; writes one PNG.

Run:  venv\\Scripts\\python.exe -m semester.report.plot_day30
"""
import csv
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from oel.stamp import stamp

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "semester" / "data" / "day30_raw.csv"
OUT = ROOT / "semester" / "report" / "figures" / "day30_intervals.png"
T95 = 2.045
CONFIGS = ("C0", "C1", "C2")


def mean_ci(xs):
    n = len(xs)
    m = sum(xs) / n
    sd = math.sqrt(sum((x - m) ** 2 for x in xs) / (n - 1))
    return m, T95 * sd / math.sqrt(n)


def main():
    rows = list(csv.DictReader(RAW.open(encoding="utf-8")))
    stats = {}
    for metric in ("on_time", "plain_route_cost"):
        for c in CONFIGS:
            m, h = mean_ci([float(r[metric]) for r in rows if r["config"] == c])
            stats[(metric, c)] = (m, h)
    fig, axes = plt.subplots(1, 2, figsize=(8, 3.4))
    for ax, metric, title in ((axes[0], "on_time", "On-time deliveries (of 43)"),
                              (axes[1], "plain_route_cost", "Plain route cost")):
        xs = list(range(len(CONFIGS)))
        ms = [stats[(metric, c)][0] for c in CONFIGS]
        hs = [stats[(metric, c)][1] for c in CONFIGS]
        ax.errorbar(xs, ms, yerr=hs, fmt="o", capsize=5, color="#1B1A17", ecolor="#1B1A17")
        ax.set_xticks(xs)
        ax.set_xticklabels(CONFIGS)
        ax.set_title(title, fontsize=10)
        ax.grid(axis="y", color="#D9D0BE", linewidth=0.6)
        ax.set_facecolor("#FBF8F1")
    fig.text(0.5, 0.01, stamp(), ha="center", fontsize=6)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT, dpi=160)
    plt.close(fig)
    print(stamp())
    for c in CONFIGS:
        mo, ho = stats[("on_time", c)]
        mr, hr = stats[("plain_route_cost", c)]
        print(f"{c}: on time {mo:.2f} +/- {ho:.2f}; plain route cost {mr:.2f} +/- {hr:.2f}")
    print("saved:", OUT)


if __name__ == "__main__":
    main()
