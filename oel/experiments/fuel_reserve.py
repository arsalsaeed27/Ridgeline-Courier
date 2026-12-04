"""Experiment: how big should the planner's fuel reserve be?

The optimal plan has zero fuel slack, so slips (which burn extra fuel) can strand the agent.
For each reserve in RESERVES: play N seeded games (oel/experiments/games.py) with our decision
loop against cfg.rival_policy (Turn 3: the Alpha-Beta blocker; before that the placeholder rival
and a plain replanner). Record win/draw/loss, the mean cost of won runs and replans.

Outputs: results/tables/fuel_reserve{,_runs}.{csv,md}, results/figures/fuel_reserve.png

    python -m oel.experiments.fuel_reserve [--quick]
"""
import dataclasses
import sys
import time

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from oel.experiments.games import play_games
from oel.experiments.stats import wilson_ci
from oel.game.agent import AgentSettings
from oel.search.registry import default_planner
from oel.stamp import save_fig, save_table
from oel.world.problem import DeliveryProblem

RESERVES = [0, 5, 10, 15, 20]
SEEDS_FULL = 30
# after a live change --quick plays fewer seeds, in *_quick files that never overwrite these
SEEDS_REDUCED = 8
TARGET_WIN_RATE = 0.80

# chart colours (single series per panel; recessive text/grid)
SERIES = "#2a78d6"
TEXT_MUTED = "#52514e"
GRID = "#e4e3df"


# ---------------------------------------------------------------- summary
def summarise(runs: pd.DataFrame, planned: dict) -> pd.DataFrame:
    rows = []
    for reserve, grp in runs.groupby("reserve"):
        n = len(grp)
        wins = int((grp.outcome == "win").sum())
        lo, hi = wilson_ci(wins, n)
        won = grp[grp.outcome == "win"]
        rows.append({
            "reserve": reserve,
            "planned_cost": planned[reserve],
            "runs": n,
            "wins": wins,
            "draws": int((grp.outcome == "draw").sum()),
            "losses": int((grp.outcome == "loss").sum()),
            "win_rate": round(wins / n, 3),
            "win_ci_low": round(lo, 3),
            "win_ci_high": round(hi, 3),
            "mean_cost_won": round(won.cost.mean(), 1) if len(won) else float("nan"),
            "mean_replans": round(grp.replans.mean(), 1),
            "mean_full_replans": round(grp.full_replans.mean(), 2),
            "mean_waits": round(grp.waits.mean(), 1),
            "mean_slips": round(grp.slips.mean(), 1),
            "deadlocks": int((grp.category == "deadlock (waiting)").sum()),
            "mean_sim_runtime_s": round(grp.runtime_s.mean(), 1),
        })
    return pd.DataFrame(rows)


def choose_reserve(summary: pd.DataFrame) -> int | None:
    """Smallest reserve with win rate >= TARGET_WIN_RATE; else the one with the best win rate
    (ties -> the smaller reserve, i.e. the cheaper plan).
    None if no reserve wins any game: then the rule has nothing to choose between."""
    if summary.win_rate.max() == 0:
        return None
    good = summary[summary.win_rate >= TARGET_WIN_RATE]
    if len(good):
        return int(good.reserve.min())
    best = summary.sort_values(["win_rate", "reserve"], ascending=[False, True])
    return int(best.reserve.iloc[0])


def plot(summary: pd.DataFrame, n_seeds: int, chosen: int):
    """Two panels (no dual axis): win rate with 95% Wilson CI, and planned cost."""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10, 4))
    x = summary.reserve.to_numpy()
    rate = summary.win_rate.to_numpy() * 100
    lo = rate - summary.win_ci_low.to_numpy() * 100
    hi = summary.win_ci_high.to_numpy() * 100 - rate

    ax1.errorbar(x, rate, yerr=[lo, hi], color=SERIES, lw=2, marker="o", ms=8,
                 capsize=4, elinewidth=1.2)
    ax1.axhline(TARGET_WIN_RATE * 100, color=TEXT_MUTED, ls="--", lw=1)
    ax1.text(x[0], TARGET_WIN_RATE * 100 + 2, f"target {TARGET_WIN_RATE:.0%}", color=TEXT_MUTED, fontsize=8)
    ax1.set_ylim(0, 105)
    ax1.set_ylabel("win rate (%), 95% Wilson CI")
    ax1.set_title(f"Win rate ({n_seeds} seeded runs per reserve)", fontsize=10)

    ax2.plot(x, summary.planned_cost, color=SERIES, lw=2, marker="o", ms=8)
    for xi, yi in zip(x, summary.planned_cost):
        ax2.annotate(f"{yi:.0f}", (xi, yi), textcoords="offset points", xytext=(0, 7),
                     ha="center", fontsize=8, color=TEXT_MUTED)
    ax2.set_ylabel("planned (no-slip) cost")
    ax2.set_title("Price of the reserve: planned cost", fontsize=10)

    for ax in (ax1, ax2):
        ax.set_xlabel("planning fuel reserve")
        ax.set_xticks(x)
        ax.grid(axis="y", color=GRID, lw=0.8)
        ax.set_axisbelow(True)
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)
        if chosen is not None:
            ax.axvline(chosen, color=TEXT_MUTED, lw=0.8, ls=":")
    note = "no reserve wins a game" if chosen is None else f" chosen: {chosen}"
    ax1.text(x[0] if chosen is None else chosen, 25, note, color=TEXT_MUTED, fontsize=8)
    fig.tight_layout()
    path = save_fig(fig, "fuel_reserve")
    plt.close(fig)
    return path


# ---------------------------------------------------------------- entry point
def run(cfg, log, reduced: bool = False, reserves=RESERVES):
    n_seeds = SEEDS_REDUCED if reduced else SEEDS_FULL
    seeds = [cfg.seed + i for i in range(n_seeds)]   # derived from BASE_SEED (or --seed)
    t0 = time.perf_counter()
    settings = AgentSettings.from_config(cfg)
    configs, planned = {}, {}
    for reserve in reserves:
        rcfg = dataclasses.replace(cfg, fuel_reserve=reserve if cfg.use_fuel else 0)
        plan = default_planner(DeliveryProblem(rcfg))
        if plan.solved:
            configs[reserve], planned[reserve] = rcfg, plan.cost
            log.info("reserve %2d: planned cost %.0f", reserve, plan.cost)
    jobs = [(configs[r], seed, cfg.rival_policy, settings) for r in configs for seed in seeds]
    runs = pd.DataFrame(play_games(jobs, log))
    runs.insert(0, "reserve", [r for r in configs for _ in seeds])
    runs["replans"] = runs.rejoin + runs.full_replans + runs.detours
    summary = summarise(runs, planned)
    chosen = choose_reserve(summary)
    save_table(summary, "fuel_reserve")
    save_table(runs, "fuel_reserve_runs")
    plot(summary, n_seeds, chosen)
    log.info("fuel reserve experiment: %d games in %.0f s; best reserve by the rule: %s",
             len(runs), time.perf_counter() - t0, chosen)
    log.info("\n%s", summary.to_string(index=False))
    return summary, chosen


if __name__ == "__main__":
    from oel.config import parse_cli
    from oel.stamp import get_logger

    run(parse_cli(sys.argv[1:]), get_logger("fuel_reserve"))
