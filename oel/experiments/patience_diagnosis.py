"""DIAGNOSIS ONLY (not a new rule): what was the situation on every fallback turn of the patient rival?

    python -m oel.experiments.patience_diagnosis

The same 30 games as the stop-check (default agent, slip cfg.slip, seeds cfg.seed + i, patient
rival). Every time the patience rule could not be met (a "fallback"), we record which of the
rival's legal moves were open, and why none satisfied the rule:
  all_blocked          no free cell next to the rival inside the window (walls, or our own cell)
  only_our_next_cell   the only open neighbour is the cell we are about to enter
  open_alternative     an open neighbour that is not our next cell existed (should not happen)
  outside_on_our_route outside the window, and the rival already stands on one of our later planned
                       cells: the approach walk has no "next step" there, so it stays put
  approach_no_path     outside the window, not on our route, and no path to our planned cells
                       that avoids our next cell
Output (stamped): results/tables/patience_diagnosis (counts) and results/tables/patience_diagnosis_turns
(one row per fallback turn).
"""
from __future__ import annotations

import time

import pandas as pd

from oel.config import load_config
from oel.experiments.games import play
from oel.game import rival as R
from oel.game.agent import AgentSettings
from oel.game.window import WAIT, Game
from oel.stamp import get_logger, save_table

N_GAMES = 30
RIVAL = "alphabeta_blocker_patient"


def classify_fallback(state) -> str:
    """Why the patience rule could not be met on this rival turn (see the module docstring)."""
    forbid = state.path[0] if state.path else None
    game = Game(state)
    if not game.in_window(state.rival):
        if state.rival in state.path[1:]:
            return "outside_on_our_route"
        return "approach_no_path"
    open_moves = [m for m in game.rival_moves(state) if m != WAIT]
    if not open_moves:
        return "all_blocked"
    allowed = [m for m in open_moves if R._ForcedGame._target(state, m) != forbid]
    return "only_our_next_cell" if not allowed else "open_alternative"


def run(cfg, log) -> pd.DataFrame:
    turns = []
    original = R.forced_move

    def recording(sim, state, k_depth):
        move = original(sim, state, k_depth)
        if move is None:
            turns.append({"seed": sim.cfg.seed, "step": sim.steps, "rival": str(state.rival),
                          "agent": str(state.agent), "next_cell": str(state.path[0] if state.path else None),
                          "situation": classify_fallback(state)})
        return move

    t0 = time.perf_counter()
    R.forced_move = recording
    try:
        for i in range(N_GAMES):
            play(cfg, cfg.seed + i, RIVAL, AgentSettings.from_config(cfg))
    finally:
        R.forced_move = original
    df = pd.DataFrame(turns, columns=["seed", "step", "rival", "agent", "next_cell", "situation"])
    counts = df.situation.value_counts().reindex(
        ["all_blocked", "only_our_next_cell", "open_alternative", "outside_on_our_route",
         "approach_no_path"], fill_value=0)
    table = pd.DataFrame({"situation": counts.index, "fallback_turns": counts.values,
                          "share_%": (100 * counts.values / max(len(df), 1)).round(1)})
    table.loc[len(table)] = ["total fallback turns", len(df), 100.0 if len(df) else 0.0]
    table.insert(0, "games", N_GAMES)
    table.insert(1, "slip", cfg.slip)
    table["note"] = "diagnosis only: the rule is unchanged (K = 5, pre-registered)"
    save_table(table, "patience_diagnosis")
    save_table(df, "patience_diagnosis_turns")
    log.info("patience diagnosis (%.0f s):\n%s", time.perf_counter() - t0, table.to_string(index=False))
    return table


if __name__ == "__main__":
    run(load_config(), get_logger("patience_diagnosis"))
