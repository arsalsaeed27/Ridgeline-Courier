"""Part C: what slips do to the agent, and what breaks at slip 0.5.

    python -m oel.experiments.slip_analysis [--quick]

Games: our decision loop (oel/game/agent.py) against cfg.rival_policy, seeds cfg.seed + i.

Outputs (stamped):
  tables/slip_sweep          per slip level: W/D/L with Wilson CIs, costs, replans, extra cost
                             (paired: the same seed at slip 0, over seeds won in both)
  tables/slip_causes         every game that was not won (and every overrun), by category and cause
  tables/slip_runs           one row per game
  tables/rival_comparison    greedy vs Alpha-Beta rival x plain replanner / loop / loop + deadlock rule
  figures/slip_sweep.png, figures/slip_replay_<k>.png (one or two games that were not won)
"""
from __future__ import annotations

import dataclasses

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from oel.experiments.games import play, play_games
from oel.experiments.stats import wilson_ci
from oel.game.agent import AgentSettings
from oel.stamp import save_fig, save_table

SLIPS = [0.0, 0.1, 0.25, 0.35, 0.5]
SEEDS = 30
REDUCED_SLIPS = [0.0, 0.25, 0.5]
REDUCED_SEEDS = 4
COLOURS = {"win": "#008a17", "draw": "#f2a600", "loss": "#d1342f"}


def _rate(rows: pd.DataFrame, outcome: str) -> str:
    n, k = len(rows), int((rows.outcome == outcome).sum())
    lo, hi = wilson_ci(k, n)
    return f"{k}/{n} ({100 * k / n:.0f}%) [{100 * lo:.0f}, {100 * hi:.0f}]"


def sweep(cfg, slips, seeds: int, log) -> pd.DataFrame:
    settings = AgentSettings.from_config(cfg)
    jobs = [(dataclasses.replace(cfg, slip=p), cfg.seed + i, cfg.rival_policy, settings)
            for p in slips for i in range(seeds)]
    runs = pd.DataFrame(play_games(jobs, log))
    runs.insert(0, "slip", [j[0].slip for j in jobs])
    return runs


def sweep_table(runs: pd.DataFrame) -> pd.DataFrame:
    base = runs[(runs.slip == 0) & (runs.outcome == "win")].set_index("seed").cost
    rows = []
    for slip, g in runs.groupby("slip"):
        won = g[g.outcome == "win"]
        paired = won[won.seed.isin(base.index)]
        extra = paired.cost - paired.seed.map(base)
        rows.append({"slip": slip, "games": len(g), "win [95% CI]": _rate(g, "win"),
                     "draw [95% CI]": _rate(g, "draw"), "loss [95% CI]": _rate(g, "loss"),
                     "mean_real_cost_all": round(g.cost.mean(), 1),
                     "mean_real_cost_won": round(won.cost.mean(), 1) if len(won) else None,
                     "paired_seeds": len(paired),
                     "mean_extra_cost_vs_slip0": round(extra.mean(), 1) if len(paired) else None,
                     "slips": round(g.slips.mean(), 1), "failed_moves": round(g.failed_moves.mean(), 1),
                     "waits": round(g.waits.mean(), 1), "triggers": round(g.triggers.mean(), 1),
                     "rejoin": round(g.rejoin.mean(), 1), "full": round(g.full_replans.mean(), 1),
                     "game_override": round(g.game_overrides.mean(), 1), "detour": round(g.detours.mean(), 1)})
    return pd.DataFrame(rows)


def causes_table(runs: pd.DataFrame) -> pd.DataFrame:
    """Share of ALL games of a slip level in each category and cause."""
    rows = []
    for slip, g in runs.groupby("slip"):
        bad = g[g.category != ""]
        for (category, cause), c in bad.groupby(["category", "cause"]):
            rows.append({"slip": slip, "category": category, "cause": cause, "games": len(c),
                         "of_all_games_%": round(100 * len(c) / len(g), 1),
                         "of_not_won_or_overrun_%": round(100 * len(c) / len(bad), 1),
                         "example_seed": int(c.seed.iloc[0])})
    return pd.DataFrame(rows, columns=["slip", "category", "cause", "games", "of_all_games_%",
                                       "of_not_won_or_overrun_%", "example_seed"])


def plot_sweep(runs: pd.DataFrame):
    """Left: outcome shares per slip level. Right: replans per game (no dual axis)."""
    fig, (left, right) = plt.subplots(1, 2, figsize=(11, 4.4))
    slips = sorted(runs.slip.unique())
    x = np.arange(len(slips))
    bottom = np.zeros(len(slips))
    for outcome, colour in COLOURS.items():
        share = np.array([100 * (runs[runs.slip == p].outcome == outcome).mean() for p in slips])
        left.bar(x, share, bottom=bottom, color=colour, label=outcome, width=0.65, edgecolor="white", lw=1.5)
        bottom += share
    left.set_ylabel("share of games (%)")
    left.legend(frameon=False, ncol=3, loc="upper center", bbox_to_anchor=(0.5, 1.1), fontsize=9)
    for column, label, colour, marker in (("rejoin", "rejoin", "#257de0", "o"), ("full_replans", "full A*", "#f47230", "s"),
                                          ("game_overrides", "game-search override", "#6a4ce2", "^"),
                                          ("detours", "deadlock detour", "#00b894", "D")):
        right.plot(x, [runs[runs.slip == p][column].mean() for p in slips], color=colour, marker=marker,
                   lw=2, label=label)
    right.set_ylabel("replans per game (mean, log scale)")
    right.set_yscale("symlog")
    right.legend(frameon=False, fontsize=8)
    for ax in (left, right):
        ax.set_xticks(x)
        ax.set_xticklabels([f"{p:g}" for p in slips])
        ax.set_xlabel("slip probability")
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)
    fig.tight_layout(rect=(0, 0, 1, 0.96))
    path = save_fig(fig, "slip_sweep")
    plt.close(fig)
    return path


def plot_replay(cfg, runs: pd.DataFrame, row, name: str):
    """Replay one game: the whole route, and a close-up of where it ended."""
    run, sim = play(dataclasses.replace(cfg, slip=float(row.slip)), int(row.seed), cfg.rival_policy,
                    AgentSettings.from_config(cfg))
    visited = [sim.agent_path[0]] + [e["cell"] for e in run.log]
    path_cells = [visited[0]]
    for before, after in zip(visited, visited[1:]):
        if abs(after[0] - before[0]) + abs(after[1] - before[1]) > 1:
            path_cells.append((np.nan, np.nan))        # a tunnel jump: no line across the map
        path_cells.append(after)
    cells = np.array(path_cells, dtype=float)
    slipped = np.array([e["cell"] for e in run.log if e["slipped"]]).reshape(-1, 2)
    fig, axes = plt.subplots(1, 2, figsize=(11, 5.4))
    end = sim.cell
    for ax, zoom in zip(axes, (False, True)):
        ax.imshow(cfg.grid == -1, cmap="Greys", vmin=0, vmax=1.6)
        ax.plot(cells[:, 1], cells[:, 0], color="#257de0", lw=1.2, label="our path")
        if len(slipped):
            ax.plot(slipped[:, 1], slipped[:, 0], ls="", marker="x", color="#f47230", ms=5, label="slip")
        for i, (r, c) in enumerate(cfg.stops):
            ax.plot(c, r, marker="s", ms=8, color="#008a17" if sim.state[2] >> i & 1 else "white", mec="black")
            ax.annotate(str(i), (c, r), fontsize=7, ha="left", va="bottom", clip_on=True)
        ax.plot(end[1], end[0], marker="o", ms=10, color="#257de0", ls="", label="where we ended")
        if sim.rival_pos:
            ax.plot(sim.rival_pos[1], sim.rival_pos[0], marker="D", ms=9, color="#d1342f", ls="", label="rival")
        if zoom:
            ax.set_xlim(end[1] - 6, end[1] + 6)
            ax.set_ylim(end[0] + 6, end[0] - 6)
    axes[0].set_title("whole game (filled square = delivered)", fontsize=9)
    axes[1].set_title("close-up of the end", fontsize=9)
    axes[0].legend(loc="upper center", bbox_to_anchor=(1.1, -0.06), ncol=4, fontsize=8, frameon=False)
    fig.text(0.5, 0.94, f"slip {row.slip:g}, seed {int(row.seed)}: {run.report.outcome}, {row.cause} "
                        f"(step {run.report.steps}, fuel {sim.state[3]})", ha="center", fontsize=10)
    path = save_fig(fig, name)
    plt.close(fig)
    return path


def comparison_table(cfg, seeds: int, log) -> pd.DataFrame:
    base = AgentSettings.from_config(cfg)
    agents = [("plain replanner (wait when blocked)", dataclasses.replace(base, use_game=False, anti_stall=False)),
              ("decision loop, no deadlock rule", dataclasses.replace(base, anti_stall=False)),
              ("decision loop + deadlock rule", base),
              ("plain replanner + deadlock rule", dataclasses.replace(base, use_game=False))]
    rivals = ["greedy_blocker", "alphabeta_blocker"]
    jobs = [(cfg, cfg.seed + i, rival, settings) for rival in rivals for _n, settings in agents for i in range(seeds)]
    games = pd.DataFrame(play_games(jobs, log))
    rows = []
    for a, rival in enumerate(rivals):
        for b, (name, _settings) in enumerate(agents):
            at = (a * len(agents) + b) * seeds
            g = games.iloc[at:at + seeds]
            rows.append({"rival": rival, "agent": name, "slip": cfg.slip, "games": len(g),
                         "win [95% CI]": _rate(g, "win"), "draw [95% CI]": _rate(g, "draw"),
                         "loss [95% CI]": _rate(g, "loss"), "mean_deliveries": round(g.deliveries.mean(), 2),
                         "mean_waits": round(g.waits.mean(), 1),
                         "deadlocks": int((g.category == "deadlock (waiting)").sum())})
    return pd.DataFrame(rows)


def run(cfg, log, reduced: bool = False):
    slips, seeds = (REDUCED_SLIPS, REDUCED_SEEDS) if reduced else (SLIPS, SEEDS)
    runs = sweep(cfg, slips, seeds, log)
    table, causes = sweep_table(runs), causes_table(runs)
    save_table(table, "slip_sweep")
    save_table(causes, "slip_causes")
    save_table(runs.drop(columns=["runtime_s"]), "slip_runs")
    plot_sweep(runs)
    # replay up to two games that were not won: the most common cause, then another category
    bad = runs[runs.outcome != "win"]
    if len(bad):
        common = bad.cause.value_counts()
        picks = [bad[bad.cause == common.index[0]].sort_values("slip", ascending=False).iloc[0]]
        others = bad[bad.category != picks[0].category]
        if len(others):
            picks.append(others[others.cause == others.cause.value_counts().index[0]].iloc[0])
        for k, row in enumerate(picks, 1):
            plot_replay(cfg, runs, row, f"slip_replay_{k}")
    if not reduced:                   # 8 more sets of games: full mode only
        comparison = comparison_table(cfg, seeds, log)
        save_table(comparison, "rival_comparison")
        log.info("rival comparison:\n%s", comparison.to_string(index=False))
    log.info("slip sweep against %s:\n%s", cfg.rival_policy, table.T.to_string())
    log.info("causes:\n%s", causes.to_string(index=False))
    return table


if __name__ == "__main__":
    import sys

    from oel.config import parse_cli
    from oel.stamp import get_logger

    run(parse_cli(sys.argv[1:]), get_logger("slip_analysis"))
