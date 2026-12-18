"""Part C figure: the tournament's win / draw / loss shares per agent, with 95% Wilson intervals.
Reads the saved rows (results/tables/tournament_runs), so it needs no games to be played.

    python -m oel.experiments.tournament_figure
"""
from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from oel.config import RESULTS_DIR
from oel.experiments.stats import wilson_ci
from oel.stamp import get_logger, save_fig

PATIENT = "patient rival (main table)"
OUTCOMES = [("win", "#008a17"), ("draw", "#f2a600"), ("loss", "#d1342f")]


def plot(runs: pd.DataFrame):
    runs = runs[runs.opponent == PATIENT]
    agents = list(dict.fromkeys(runs.agent))
    fig, ax = plt.subplots(figsize=(7.5, 3.8))
    width = 0.26
    for k, (outcome, colour) in enumerate(OUTCOMES):
        shares, lows, highs = [], [], []
        for agent in agents:
            g = runs[runs.agent == agent]
            n, hits = len(g), int((g.outcome == outcome).sum())
            lo, hi = wilson_ci(hits, n)
            shares.append(100 * hits / n)
            lows.append(100 * (hits / n - lo))
            highs.append(100 * (hi - hits / n))
        x = np.arange(len(agents)) + (k - 1) * width
        ax.bar(x, shares, width, color=colour, label=outcome,
               yerr=[lows, highs], capsize=3, error_kw={"lw": 1})
        for xi, s in zip(x, shares):
            ax.annotate(f"{s:.0f}%", (xi, s), textcoords="offset points", xytext=(0, 4), ha="center", fontsize=7)
    ax.set_xticks(np.arange(len(agents)))
    ax.set_xticklabels(agents, fontsize=8)
    ax.set_ylabel("share of 100 games (%)")
    ax.set_ylim(0, 105)
    ax.set_title("Tournament against the patient blocker, slip 0.25 (95% Wilson intervals)", fontsize=9)
    ax.legend(frameon=False, ncol=3, fontsize=8)
    ax.grid(axis="y", color="#e4e3df", lw=0.7)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    fig.tight_layout(rect=(0, 0, 1, 0.97))
    path = save_fig(fig, "tournament_outcomes")
    plt.close(fig)
    return path


if __name__ == "__main__":
    runs = pd.read_csv(RESULTS_DIR / "tables" / "tournament_runs.csv", comment="#")
    path = plot(runs)
    get_logger("tournament_figure").info("saved %s", path.name)
