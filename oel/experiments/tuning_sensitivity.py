"""Part C: one-at-a-time sensitivity of OUR agent's evaluation weights, and the tuned agent.

RULE WRITTEN BEFORE ANY TUNING RUN (decision of 2026-12-17; tuning seeds only):
  - Parameters: the six evaluation weights + DELIVERY_BONUS + DELIVERY_DELAY_PENALTY (8 numbers).
  - Each parameter alone at 0.5x and 2x its default; all others at default. 20 games per setting,
    against the PATIENT rival (the rival keeps its default weights; only our agent changes).
  - Score = points (win rate + 0.5 x draw rate). TIE-BREAKER = mean deliveries (higher is better),
    applied when points are equal. Ranking is by |change| of the setting vs the baseline.
  - Tuned agent ("tuned"): for each parameter keep the level (0.5x, 1x or 2x) with the best score
    (points, then mean deliveries); if none beats the default, keep 1x. The parameters are then
    combined in one step. Interactions between parameters are NOT searched (no second round:
    the second coordinate search was dropped by decision).
  - Tuning seeds: BASE_SEED + 1000 + i, i < 20. Tournament seeds: BASE_SEED + 5000 + i, i < 100.
    `check_disjoint` asserts they never overlap.
Outputs (stamped): results/tables/tuning_sensitivity, results/tables/tuned_weights.json.
    python -m oel.experiments.tuning_sensitivity
"""
from __future__ import annotations

import dataclasses
import json
import time

import pandas as pd

from oel.config import BASE_SEED, RESULTS_DIR, load_config
from oel.experiments.games import play_games
from oel.experiments.stats import wilson_ci
from oel.game.agent import AgentSettings
from oel.game.evaluation import DEFAULT_WEIGHTS
from oel.stamp import get_logger, save_table, stamp

TUNING_SEEDS = [BASE_SEED + 1000 + i for i in range(20)]
TOURNAMENT_SEEDS = [BASE_SEED + 5000 + i for i in range(100)]
FACTORS = (0.5, 2.0)
DEFAULT_DELIVERY = (5.0, 0.5)                    # window.DELIVERY_BONUS, DELIVERY_DELAY_PENALTY
RIVAL = "alphabeta_blocker_patient"
TUNED_FILE = RESULTS_DIR / "tables" / "tuned_weights.json"


def check_disjoint(tuning, tournament) -> None:
    """Tuning and tournament must never share a game seed (else the tournament is not out-of-sample)."""
    overlap = set(tuning) & set(tournament)
    assert not overlap, f"tuning and tournament seeds overlap: {sorted(overlap)[:5]}"


def base_setting() -> dict:
    return {**{k: float(v) for k, v in DEFAULT_WEIGHTS.items()},
            "delivery_bonus": DEFAULT_DELIVERY[0], "delay_penalty": DEFAULT_DELIVERY[1]}


def agent_for(setting: dict, base: AgentSettings) -> AgentSettings:
    """Our agent with these eight numbers (the rival is never given them)."""
    weights = tuple(sorted((k, v) for k, v in setting.items() if k in DEFAULT_WEIGHTS))
    delivery = (setting["delivery_bonus"], setting["delay_penalty"])
    return dataclasses.replace(base, weights=weights, delivery=delivery)


def settings_list() -> list:
    """[(parameter, factor, setting dict)]: the baseline first (factor 1.0), then each change."""
    base = base_setting()
    out = [("(baseline)", 1.0, base)]
    for name in base:
        for f in FACTORS:
            out.append((name, f, {**base, name: base[name] * f}))
    return out


def summarise_group(rows: list) -> dict:
    n = len(rows)
    wins = sum(r["outcome"] == "win" for r in rows)
    draws = sum(r["outcome"] == "draw" for r in rows)
    losses = n - wins - draws
    lo, hi = wilson_ci(wins, n)
    return {"games": n, "wins": wins, "draws": draws, "losses": losses,
            "win_rate": wins / n, "win_95ci": f"[{100*lo:.0f}, {100*hi:.0f}]%",
            "points": wins / n + 0.5 * draws / n,
            "mean_deliveries": sum(r["deliveries"] for r in rows) / n}


REDUCED_SEEDS = 8


def run(cfg, log, reduced: bool = False) -> pd.DataFrame:
    """Full: 20 games per setting, writes tuned_weights.json. Reduced (quick): 8 games per setting,
    writes only the _quick table; it never overwrites the full tuned weights used by the tournament."""
    check_disjoint(TUNING_SEEDS, TOURNAMENT_SEEDS)
    seeds = TUNING_SEEDS[:REDUCED_SEEDS] if reduced else TUNING_SEEDS
    t0 = time.perf_counter()
    base = AgentSettings.from_config(cfg)
    grid = settings_list()
    jobs = [(cfg, seed, RIVAL, agent_for(s, base))
            for _p, _f, s in grid for seed in seeds]
    rows = play_games(jobs, log)
    per_setting = [summarise_group(rows[i * len(seeds):(i + 1) * len(seeds)])
                   for i in range(len(grid))]
    baseline = per_setting[0]
    table = []
    for (param, factor, setting), stats in zip(grid, per_setting):
        table.append({"parameter": param, "factor": factor,
                      "value": round(setting[param], 3) if param != "(baseline)" else None,
                      **stats, "points_change_vs_baseline": round(stats["points"] - baseline["points"], 3),
                      "deliveries_change_vs_baseline": round(stats["mean_deliveries"] - baseline["mean_deliveries"], 3)})
    table = pd.DataFrame(table)
    save_table(table, "tuning_sensitivity")
    if reduced:
        log.info("tuning sensitivity, QUICK (%.0f s); the full tuned weights are not recomputed:\n%s",
                 time.perf_counter() - t0, table.to_string(index=False))
        return table

    tuned = dict(base_setting())
    choice = {}
    for name in base_setting():
        options = [(i, g) for i, g in enumerate(grid) if g[0] == name] + [(0, grid[0])]
        best = max(options, key=lambda ig: (per_setting[ig[0]]["points"],
                                            per_setting[ig[0]]["mean_deliveries"], ig[1][1] == 1.0))
        choice[name] = best[1][1]
        tuned[name] = best[1][2][name]
    payload = {"stamp": stamp(), "rule": "one-at-a-time, tie-break mean deliveries, tuning seeds only",
               "tuning_seeds": f"{TUNING_SEEDS[0]}..{TUNING_SEEDS[-1]}", "rival": RIVAL,
               "levels_chosen": choice, "baseline": base_setting(), "tuned": tuned}
    TUNED_FILE.write_text(json.dumps(payload, indent=1), encoding="utf-8")
    log.info("tuning sensitivity (%.0f s):\n%s", time.perf_counter() - t0, table.to_string(index=False))
    log.info("tuned weights: %s", tuned)
    return table


def load_tuned() -> AgentSettings:
    """The tuned agent's settings, from the saved file (raises if tuning has not been run)."""
    payload = json.loads(TUNED_FILE.read_text(encoding="utf-8"))
    base = AgentSettings.from_config(load_config())
    return agent_for(payload["tuned"], base)


if __name__ == "__main__":
    run(load_config(), get_logger("tuning_sensitivity"))
