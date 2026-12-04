"""Part C: why is the real cost so far above the planned cost? Paired runs on the same seeds.

    python -m oel.experiments.cost_gap

Four cases per seed:  (a) no slip, no rival   (b) slip only   (c) rival only   (d) both.
(a) must equal the planned cost exactly; the run stops with an error if it doesn't.

Real cost is only comparable between FINISHED deliveries (a run that stops early paid less), so
cost is averaged over the seeds won in all four cases. If fewer than 10 seeds are, the cost to
reach the FIRST delivery is compared as well, over the seeds that delivered something in all four.
Slip alone is also compared on the whole delivery over the seeds won in (a) and (b).
The tables say which metric and how many seeds each number uses.

Outputs (stamped): tables/cost_gap, tables/cost_gap_contributions, tables/cost_gap_demo
"""
from __future__ import annotations

import dataclasses

import numpy as np
import pandas as pd

from oel.experiments.games import play_games
from oel.game.agent import AgentSettings
from oel.stamp import save_table

SEEDS = 30
REDUCED_SEEDS = 8
MIN_COMMON = 10
CASES = ["(a) no slip, no rival", "(b) slip only", "(c) rival only", "(d) slip and rival"]


def case_jobs(cfg, seeds) -> list:
    settings = AgentSettings.from_config(cfg)
    calm = dataclasses.replace(cfg, slip=0.0)
    cases = [(calm, "none"), (cfg, "none"), (calm, cfg.rival_policy), (cfg, cfg.rival_policy)]
    return [(c, seed, rival, settings) for c, rival in cases for seed in seeds]


def _common(frames, column, condition) -> list:
    """Seeds for which `condition` holds in all four cases."""
    sets = [set(f.seed[condition(f)]) for f in frames]
    return sorted(set.intersection(*sets))


def analyse(frames, planned_recharges: float) -> tuple:
    won = _common(frames, "cost", lambda f: f.outcome == "win")
    metrics = [("cost of the whole delivery", "cost", won)]
    if len(won) < MIN_COMMON:
        delivered = _common(frames, "first_delivery_cost", lambda f: f.first_delivery_cost.notna())
        metrics.append(("cost to the first delivery", "first_delivery_cost", delivered))
    rows = []
    for name, f in zip(CASES, frames):
        row = {"case": name, "games": len(f), "wins": int((f.outcome == "win").sum()),
               "draws": int((f.outcome == "draw").sum()), "losses": int((f.outcome == "loss").sum())}
        for label, column, seeds in metrics:
            values = f[f.seed.isin(seeds)][column]
            row[f"{label} (n={len(seeds)})"] = round(float(values.mean()), 1) if len(seeds) else None
        row.update(mean_failed_moves=round(f.failed_moves.mean(), 1), mean_waits=round(f.waits.mean(), 1),
                   mean_slips=round(f.slips.mean(), 1),
                   mean_extra_recharges=round(f.recharges.mean() - planned_recharges, 2),
                   mean_game_overrides=round(f.game_overrides.mean(), 1))
        rows.append(row)
    contributions = []
    for label, column, seeds in metrics:
        if not seeds:
            contributions.append({"metric": label, "seeds": 0, "factor": "no common seed", "extra_cost": None})
            continue
        a, b, c, d = (float(f[f.seed.isin(seeds)][column].mean()) for f in frames)
        for factor, value in (("baseline (a)", a), ("slip alone (b - a)", b - a), ("rival alone (c - a)", c - a),
                              ("interaction (d - b - c + a)", d - b - c + a), ("total gap (d - a)", d - a)):
            contributions.append({"metric": label, "seeds": len(seeds), "factor": factor,
                                  "extra_cost": round(value, 1)})
    # slip without a rival: the seeds finished with AND without slip (no third case needed)
    a, b = frames[0], frames[1]
    pair = sorted(set(a.seed[a.outcome == "win"]) & set(b.seed[b.outcome == "win"]))
    if pair:
        calm, slippy = (float(f[f.seed.isin(pair)].cost.mean()) for f in (a, b))
        label = "cost of the whole delivery, (a) and (b) only"
        for factor, value in (("baseline (a)", calm), ("slip alone (b - a)", slippy - calm)):
            contributions.append({"metric": label, "seeds": len(pair), "factor": factor,
                                  "extra_cost": round(value, 1)})
    return pd.DataFrame(rows), pd.DataFrame(contributions)


def run(cfg, log, reduced: bool = False):
    n = REDUCED_SEEDS if reduced else SEEDS
    seeds = [cfg.seed + i for i in range(n)]
    games = pd.DataFrame(play_games(case_jobs(cfg, seeds), log))
    frames = [games.iloc[k * n:(k + 1) * n] for k in range(4)]
    a = frames[0]
    wrong = a[(a.outcome != "win") | (a.cost != a.planned_cost)]
    if len(wrong):
        raise RuntimeError("BUG: without slip and rival the real cost must equal the planned cost:\n"
                           + wrong[["seed", "outcome", "cost", "planned_cost"]].to_string(index=False))
    table, contributions = analyse(frames, float(a.recharges.iloc[0]))
    save_table(table, "cost_gap")
    save_table(contributions, "cost_gap_contributions")
    # the default demo seed on its own (cfg.seed is the first of the seeds above)
    demo = pd.concat([f.iloc[[0]] for f in frames])[
        ["outcome", "cost", "planned_cost", "first_delivery_cost", "deliveries", "steps", "slips",
         "failed_moves", "waits", "recharges", "game_overrides"]]
    demo.insert(0, "case", CASES)
    save_table(demo, "cost_gap_demo")
    log.info("check: (a) equals the planned cost %.0f on all %d seeds", a.planned_cost.iloc[0], n)
    log.info("cost gap:\n%s", table.T.to_string())
    log.info("contributions:\n%s", contributions.to_string(index=False))
    log.info("demo seed:\n%s", demo.to_string(index=False))
    return table
