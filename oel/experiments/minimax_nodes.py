"""Part C: how many nodes Minimax and Alpha-Beta (with each ordering variant) search.

    python -m oel.experiments.minimax_nodes [--quick]

Same 50 saved positions for everything (oel/game/positions.py), depths 2 .. the rival's depth
limit (6). Cheap enough to run completely in --quick (about 1 minute).

Outputs (stamped):
  tables/minimax_nodes            Minimax per depth (+ how often the best root move is tied)
  tables/alphabeta_nodes          MAIN TABLE: Minimax vs every ordering variant vs the best case
  tables/alphabeta_by_position    the same, split by where the rival is
  tables/alphabeta_runs           one row per position x depth x algorithm
  tables/alphabeta_gap            why we are above the theoretical best (deepest depth)
  tables/delivery_fix_summary     per depth: root moves the delivery bonus changed
  tables/delivery_fix_changes     those moves, each with the reason
  figures/alphabeta_nodes.png     nodes vs depth, log scale
"""
from __future__ import annotations

import dataclasses
import math
import time

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from oel.config import load_config
from oel.experiments.stats import bootstrap_mean_ci
from oel.game.minimax import alphabeta, effective_branching_factor, minimax
from oel.game.ordering import VARIANTS, Ordering
from oel.game.positions import sampled_positions
from oel.game.window import Game
from oel.stamp import save_fig, save_table

N_POSITIONS = 50
MIN_DEPTH = 2
QUICK_MAX_DEPTH = 6             # a live change of --rival-depth above this is full mode only
REDUCED_POSITIONS = 10          # after a live change --quick: fewer positions, shallower,
REDUCED_MAX_DEPTH = 4           # and without the delivery-fix and gap analyses
ON_PATH = 1                     # rival within 1 cell (Manhattan) of a path cell = "on our path"
MINIMAX = "minimax"
BEST_CASE = "theoretical best"
# colour + marker per line (reference categorical order; markers so colour isn't the only cue)
STYLE = {MINIMAX: ("#257de0", "o"), "none": ("#f47230", "s"), "static": ("#00b894", "^"),
         "static+killer": ("#f2a600", "D"), "ours": ("#ee7fac", "v"), "ours+table": ("#008a17", "P")}


def depths_for(cfg) -> range:
    top = max(MIN_DEPTH, cfg.rival_depth)
    if cfg.quick:
        top = min(top, QUICK_MAX_DEPTH)
    return range(MIN_DEPTH, top + 1)


def position_type(s) -> str:
    gap = min(abs(s.rival[0] - r) + abs(s.rival[1] - c) for r, c in (s.path or (s.agent,)))
    return "rival on or next to our path" if gap <= ON_PATH else "rival off our path (2+ cells)"


def minimal_tree_nodes(b: float, depth: int) -> float:
    """Knuth & Moore: with PERFECT ordering, Alpha-Beta on a uniform tree evaluates
    b^ceil(d/2) + b^floor(d/2) - 1 leaves at depth d (about b^(d/2)). Summed over every level
    0..d this gives the fewest NODES, comparable with our node counts."""
    return sum(b ** math.ceil(k / 2) + b ** (k // 2) - 1 for k in range(depth + 1))


def search_all(positions, depths) -> pd.DataFrame:
    """One row per position x depth x algorithm."""
    # warm up the evaluation's caches (h_ours) first, so the first algorithm timed doesn't pay
    # for work the later ones get for free
    for s in positions:
        minimax(Game(s), s, max(depths))
    rows = []
    for depth in depths:
        for i, s in enumerate(positions):
            game = Game(s)
            move, value, st = minimax(game, s, depth)
            tied = sum(v == value for _, v in st["root_values"]) > 1
            b = effective_branching_factor(st["nodes"], depth)
            best_case = minimal_tree_nodes(b, depth)
            base = {"position": i, "type": position_type(s), "depth": depth, "tied_best": tied}
            rows.append({**base, "algorithm": MINIMAX, "move": move, "value": value, "nodes": st["nodes"],
                         "final_nodes": st["nodes"], "time_ms": st["time_s"] * 1000, "ebf": b,
                         "cutoffs": 0, "first_move_cutoffs": 0, "minimax_nodes": st["nodes"],
                         "best_case_nodes": best_case})
            for name in VARIANTS:
                m2, v2, st2 = alphabeta(game, s, depth, ordering=name)
                rows.append({**base, "algorithm": name, "move": m2, "value": v2, "nodes": st2["nodes"],
                             "final_nodes": st2["final_nodes"], "time_ms": st2["time_s"] * 1000,
                             "ebf": effective_branching_factor(st2["nodes"], depth),
                             "cutoffs": st2["cutoffs"], "first_move_cutoffs": st2["first_move_cutoffs"],
                             "minimax_nodes": st["nodes"], "best_case_nodes": best_case})
    return pd.DataFrame(rows)


def saved_pct(part: float, whole: float) -> float:
    return round(100 * (1 - part / whole), 1)


def summarise(g: pd.DataFrame) -> dict:
    """One table row for the runs of one (depth, algorithm) group."""
    mean, low, high = bootstrap_mean_ci(g.nodes)
    cut = g.cutoffs.sum()
    return {"positions": len(g), "mean_nodes": round(mean, 1), "ci95": f"[{low:.0f}, {high:.0f}]",
            "saved_vs_minimax_%": saved_pct(g.nodes.sum(), g.minimax_nodes.sum()),
            "mean_final_iteration_nodes": round(g.final_nodes.mean(), 1),
            "mean_time_ms": round(g.time_ms.mean(), 2), "eff_branching": round(g.ebf.mean(), 2),
            "first_move_cutoff_%": round(100 * g.first_move_cutoffs.sum() / cut, 1) if cut else None,
            "worse_than_minimax": int((g.nodes > g.minimax_nodes).sum())}


def main_table(runs: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for depth, at_depth in runs.groupby("depth"):
        tie = round(100 * at_depth[at_depth.algorithm == MINIMAX].tied_best.mean(), 1)
        for name in [MINIMAX, *VARIANTS]:
            g = at_depth[at_depth.algorithm == name]
            rows.append({"depth": depth, "algorithm": name, **summarise(g), "tied_best_root_%": tie})
        g = at_depth[at_depth.algorithm == MINIMAX]
        mean, low, high = bootstrap_mean_ci(g.best_case_nodes)
        rows.append({"depth": depth, "algorithm": BEST_CASE, "positions": len(g), "mean_nodes": round(mean, 1),
                     "ci95": f"[{low:.0f}, {high:.0f}]",
                     "saved_vs_minimax_%": saved_pct(g.best_case_nodes.sum(), g.nodes.sum()),
                     "tied_best_root_%": tie})
    return pd.DataFrame(rows)


def minimax_table(runs: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for depth, g in runs[runs.algorithm == MINIMAX].groupby("depth"):
        mean, low, high = bootstrap_mean_ci(g.nodes)
        rows.append({"depth": depth, "positions": len(g), "mean_nodes": round(mean, 1),
                     "ci95": f"[{low:.0f}, {high:.0f}]", "max_nodes": int(g.nodes.max()),
                     "mean_time_ms": round(g.time_ms.mean(), 2), "eff_branching": round(g.ebf.mean(), 2),
                     "tied_best_root": f"{int(g.tied_best.sum())}/{len(g)}",
                     "tied_best_root_%": round(100 * g.tied_best.mean(), 1)})
    return pd.DataFrame(rows)


def by_position_table(runs: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for (kind, depth, name), g in runs[runs.algorithm != MINIMAX].groupby(["type", "depth", "algorithm"],
                                                                          sort=False):
        rows.append({"type": kind, "depth": depth, "algorithm": name, **summarise(g),
                     "mean_minimax_nodes": round(g.minimax_nodes.mean(), 1),
                     "tied_best_root_%": round(100 * g.tied_best.mean(), 1)})
    return pd.DataFrame(rows).sort_values(["type", "depth"], kind="stable")


# ---------------------------------------------------------------- why not the theoretical best?
class PerfectOrdering(Ordering):
    """An ORACLE for the analysis only: sorts every node's moves by their true Minimax value.
    It shows how few nodes Alpha-Beta needs on OUR trees if the order were perfect. `memo` also
    records, per inner node, whether two or more moves share the best value (a tie)."""

    def __init__(self, game, depth: int):
        super().__init__(game)
        self.depth = depth
        self.memo = {}                    # (state, depth left) -> (value, tied)

    def value(self, state, left: int) -> float:
        if left == 0 or self.game.is_terminal(state)[0]:
            return self.game.evaluate(state)
        if (state, left) not in self.memo:
            values = [self.value(self.game.result(state, m), left - 1) for m in self.game.moves(state)]
            best = max(values) if state.to_move == "agent" else min(values)
            self.memo[(state, left)] = (best, len(values) > 1 and values.count(best) > 1)
        return self.memo[(state, left)][0]

    def order(self, state, moves, ply):
        sign = -1 if state.to_move == "agent" else 1
        left = self.depth - ply - 1
        return sorted(moves, key=lambda m: sign * self.value(self.game.result(state, m), left))


def gap_table(runs: pd.DataFrame, positions, depth: int) -> pd.DataFrame:
    """Mean nodes at `depth`, from the formula down to what we search, one cause per row."""
    perfect, no_tie_rule, tied, inner = [], [], 0, 0
    for s in positions:
        game = Game(s)
        oracle = PerfectOrdering(game, depth)
        perfect.append(alphabeta(game, s, depth, ordering=oracle)[2]["nodes"])
        tied += sum(t for _, t in oracle.memo.values())
        inner += len(oracle.memo)
        no_tie_rule.append(alphabeta(game, s, depth, ordering="static+killer", exact_ties=False)[2]["nodes"])
    at = runs[runs.depth == depth]
    mean = lambda name, column="nodes": at[at.algorithm == name][column].mean()       # noqa: E731
    rows = [("formula b^(d/2) (uniform tree, perfect order)", mean(MINIMAX, "best_case_nodes")),
            ("perfect (oracle) order on our real trees", sum(perfect) / len(perfect)),
            ("ours: last iteration only", mean("ours", "final_nodes")),
            ("static+killer without the root tie rule", sum(no_tie_rule) / len(no_tie_rule)),
            ("static+killer", mean("static+killer")),
            ("ours: all iterations", mean("ours")),
            ("ours+table: all iterations", mean("ours+table")),
            ("no ordering (none)", mean("none")),
            ("Minimax (no pruning)", mean(MINIMAX))]
    table = pd.DataFrame(rows, columns=["search", "mean_nodes"])
    table["x_formula"] = (table.mean_nodes / table.mean_nodes.iloc[0]).round(2)
    table["mean_nodes"] = table.mean_nodes.round(1)
    table.insert(0, "depth", depth)
    table["inner_nodes_with_tied_best_%"] = round(100 * tied / inner, 1)
    return table


# ---------------------------------------------------------------- the delivery fix, before / after
def first_delivery(game: Game, state, move: str, depth: int):
    """Play `move` and then Minimax's best replies; the number of OUR move that delivers the
    target (1 = this one), or None if the line doesn't deliver within the depth."""
    s = game.result(state, move)
    for left in range(depth - 1, -1, -1):
        if game.target_delivered(s):
            return s.step - state.step
        if left == 0 or game.is_terminal(s)[0]:
            return None
        s = game.result(s, minimax(game, s, left)[0])


def delivery_fix_changes(positions, depths) -> tuple:
    """(summary per depth, one row per changed root move). "before" = the bonus switched off."""
    summary, changes = [], []
    for depth in depths:
        count = 0
        for i, s in enumerate(positions):
            before = Game(s, delivery_bonus=0.0, delay_penalty=0.0)
            after = Game(s)
            old, _, old_stats = minimax(before, s, depth)
            new, new_value, new_stats = minimax(after, s, depth)
            if old == new:
                continue
            count += 1
            d_new, d_old = first_delivery(after, s, new, depth), first_delivery(after, s, old, depth)
            values = dict(new_stats["root_values"])
            if d_new is not None and d_old is None:
                reason = (f"{new} delivers stop {s.target_stop} (our move {d_new} of the line); "
                          f"{old} did not deliver within the depth")
            elif d_new is not None and d_new < d_old:
                reason = f"{new} delivers sooner (our move {d_new} instead of {d_old}): delay penalty"
            elif d_new is not None:
                reason = (f"both lines deliver (move {d_new} vs {d_old}); the bonus now decides: "
                          f"{values[new]:.2f} vs {values[old]:.2f}")
            else:
                reason = (f"neither best line delivers, but a delivery threat or reply elsewhere in the "
                          f"tree is scored higher: {values[new]:.2f} vs {values[old]:.2f}")
            changes.append({"depth": depth, "position": i, "agent": str(s.agent), "rival": str(s.rival),
                            "target_stop": s.target_stop, "move_before": old, "move_after": new,
                            "reason": reason})
        # we move on plies 1, 3, 5: a delivery needs the stop within ceil(depth / 2) of our moves
        reachable = sum(s.target_stop is not None
                        and s.ctx.agent_steps[s.target_stop][s.agent] <= (depth + 1) // 2 for s in positions)
        summary.append({"depth": depth, "changed": count, "positions": len(positions),
                        "positions_with_target_in_reach": int(reachable)})
    return pd.DataFrame(summary), pd.DataFrame(changes)


# ---------------------------------------------------------------- the figure
def plot(table: pd.DataFrame):
    fig, ax = plt.subplots(figsize=(9, 5.5))
    for name, (colour, marker) in STYLE.items():
        g = table[table.algorithm == name]
        ax.plot(g.depth, g.mean_nodes, color=colour, marker=marker, ms=6, lw=2, label=name)
    best = table[table.algorithm == BEST_CASE]
    ax.plot(best.depth, best.mean_nodes, color="#666666", lw=1.5, ls="--", label=BEST_CASE)
    ax.set_yscale("log")
    ax.set_xticks(sorted(table.depth.unique()))
    ax.set_xlabel("search depth (plies)")
    ax.set_ylabel("mean nodes searched (log scale)")
    ax.set_title(f"Nodes searched on the same {int(table.positions.iloc[0])} positions", fontsize=11)
    ax.grid(color="#e4e3df", lw=0.7)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.legend(frameon=False, fontsize=9)
    fig.tight_layout(rect=(0, 0, 1, 0.97))
    path = save_fig(fig, "alphabeta_nodes")
    plt.close(fig)
    return path


def handmade_table(cfg) -> pd.DataFrame:
    """Root values of the hand-made positions at depth 3, without and with the delivery fix."""
    from oel.game.positions import hand_made_positions
    rows = []
    for name, state, correct, _why in hand_made_positions(cfg):
        for label, kw in (("without fix", dict(delivery_bonus=0.0, delay_penalty=0.0)), ("with fix", {})):
            game = Game(state, **kw)
            move, value, st = minimax(game, state, 3)
            values = dict(st["root_values"])
            rows.append({"position": name, "setting": label, "chosen": move, "correct": "/".join(sorted(correct)),
                         "value_S": round(values.get("S", float("nan")), 4),
                         "value_E": round(values.get("E", float("nan")), 4),
                         "value_WAIT": round(values.get("WAIT", float("nan")), 4)})
    return pd.DataFrame(rows)


def analyses(positions, runs, depths, log) -> None:
    """The two analyses that only the full-size run does."""
    save_table(handmade_table(load_config()), "minimax_handmade")
    summary, changes = delivery_fix_changes(positions, depths)
    if len(changes) == 0:
        changes = pd.DataFrame(columns=["depth", "position", "move_before", "move_after", "reason"])
    save_table(changes, "delivery_fix_changes")
    save_table(summary, "delivery_fix_summary")
    gap = gap_table(runs, positions, max(depths))
    save_table(gap, "alphabeta_gap")
    log.info("why above the theoretical best:\n%s", gap.to_string(index=False))
    log.info("root moves changed by the delivery bonus:\n%s", summary.to_string(index=False))


def run(cfg, log, reduced: bool = False):
    t0 = time.perf_counter()
    depths = depths_for(cfg)
    if reduced:
        depths = range(MIN_DEPTH, min(max(depths), REDUCED_MAX_DEPTH) + 1)
    # positions come from runs at the INSTANCE slip, so --slip doesn't change the node counts
    positions = sampled_positions(dataclasses.replace(cfg, slip=load_config().slip),
                                  REDUCED_POSITIONS if reduced else N_POSITIONS)
    runs = search_all(positions, depths)
    table = main_table(runs)
    save_table(minimax_table(runs), "minimax_nodes")
    save_table(table, "alphabeta_nodes")
    save_table(by_position_table(runs), "alphabeta_by_position")
    save_table(runs.round(3), "alphabeta_runs")
    if not reduced:
        analyses(positions, runs, depths, log)
    plot(table)
    log.info("Minimax nodes:\n%s", minimax_table(runs).to_string(index=False))
    log.info("Minimax vs Alpha-Beta:\n%s", table.to_string(index=False))
    log.info("node-count experiment: %.0f s", time.perf_counter() - t0)
    return table


if __name__ == "__main__":
    import sys

    from oel.config import parse_cli
    from oel.stamp import get_logger

    run(parse_cli(sys.argv[1:]), get_logger("minimax_nodes"))
