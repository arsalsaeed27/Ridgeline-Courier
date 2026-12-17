"""Part C: the tournament. Three agents against the PATIENT rival, slip cfg.slip (0.25), seeds
BASE_SEED + 5000 + i. 100 games per agent (reduced: 8). Wilson 95% intervals.

Agents:
  (a) plain replanner: our A* plan with rejoin / wait / full replan; NO game search, NO deadlock rule
  (b) game search, default evaluation weights (the default agent)
  (c) game search, TUNED weights (oel/experiments/tuning_sensitivity.py, tuning seeds only)

Outputs (stamped): tournament_main, tournament_nonwins (every non-win by category and cause),
tournament_runs (one row per game), tournament_replay_win and tournament_replay_nonwin (figures).
    python -m oel.experiments.tournament
"""
from __future__ import annotations

import dataclasses
import time

import pandas as pd

from oel.experiments.games import play_games
from oel.experiments.slip_analysis import plot_replay
from oel.experiments.stats import wilson_ci
from oel.experiments.tuning_sensitivity import RIVAL, TOURNAMENT_SEEDS, TUNING_SEEDS, check_disjoint, load_tuned
from oel.game.agent import AgentSettings
from oel.stamp import get_logger, quick_label, save_table

N_FULL = 100
N_REDUCED = 8
CATEGORIES = ["deadlock (waiting)", "stranded", "fuel or detour loop", "other"]


def agents(cfg) -> list:
    base = AgentSettings.from_config(cfg)
    return [("(a) plain replanner", dataclasses.replace(base, use_game=False, anti_stall=False)),
            ("(b) game search, default weights", base),
            ("(c) game search, tuned weights", load_tuned())]


def _ci(k: int, n: int) -> str:
    lo, hi = wilson_ci(k, n)
    return f"{k}/{n} ({100*k/n:.0f}%) [{100*lo:.0f}, {100*hi:.0f}]"


def run(cfg, log, reduced: bool = False):
    n = N_REDUCED if reduced else N_FULL
    seeds = TOURNAMENT_SEEDS[:n]
    check_disjoint(TUNING_SEEDS, seeds)
    t0 = time.perf_counter()
    with quick_label(f"QUICK, n={n}" if reduced else None):
        named = agents(cfg)
        jobs = [(cfg, seed, RIVAL, settings) for _name, settings in named for seed in seeds]
        rows = pd.DataFrame(play_games(jobs, log))
        rows.insert(0, "agent", [name for name, _s in named for _ in seeds])
        rows.insert(1, "slip", cfg.slip)            # the replay figures need the slip of each game
        main, nonwins = [], []
        for name, g in rows.groupby("agent", sort=False):
            wins = int((g.outcome == "win").sum())
            draws = int((g.outcome == "draw").sum())
            losses = len(g) - wins - draws
            won = g[g.outcome == "win"]
            main.append({"agent": name, "games": len(g), "win": _ci(wins, len(g)),
                         "draw": _ci(draws, len(g)), "loss": _ci(losses, len(g)),
                         "mean_cost_of_wins": round(won.cost.mean(), 1) if len(won) else None,
                         "mean_deliveries": round(g.deliveries.mean(), 2),
                         "mean_waits": round(g.waits.mean(), 1),
                         "mean_slips": round(g.slips.mean(), 1)})
            bad = g[g.outcome != "win"]
            for (cat, cause), c in bad.groupby(["category", "cause"]):
                nonwins.append({"agent": name, "category": cat, "cause": cause, "games": len(c),
                                "of_all_games_%": round(100 * len(c) / len(g), 1)})
        main_t = pd.DataFrame(main)
        nonwin_t = pd.DataFrame(nonwins, columns=["agent", "category", "cause", "games", "of_all_games_%"])
        save_table(main_t, "tournament_main")
        save_table(nonwin_t, "tournament_nonwins")
        save_table(rows.drop(columns=["runtime_s"]), "tournament_runs")

        default = rows[rows.agent == named[1][0]].reset_index(drop=True)
        patient_cfg = dataclasses.replace(cfg, rival_policy=RIVAL)
        if (default.outcome == "win").any():
            win = default[default.outcome == "win"].iloc[0]
            plot_replay(patient_cfg, default, win, "tournament_replay_win")
            win_note = f"a win (seed {int(win.seed)})"
        else:
            win_note = "NO win in this row: the closest game (most deliveries) instead"
        nonwin = default[default.outcome != "win"].sort_values("deliveries", ascending=False).iloc[0]
        plot_replay(patient_cfg, default, nonwin, "tournament_replay_nonwin")
    log.info("tournament (%.0f s; replay figure: %s):\n%s", time.perf_counter() - t0, win_note,
             main_t.to_string(index=False))
    log.info("non-wins:\n%s", nonwin_t.to_string(index=False))
    return main_t


if __name__ == "__main__":
    import sys

    from oel.config import parse_cli

    cfg = parse_cli(sys.argv[1:])
    run(cfg, get_logger("tournament"), reduced=cfg.quick)
