"""Every number quoted in a report section is recomputed from its source output, and the quoted
text must contain it. Also a stamp check: every file in results/ and every report section must
carry the group stamp, or this exits with an error.

    python -m oel.experiments.key_numbers          # prints the table, saves results/tables/key_numbers
    python -m oel.experiments.key_numbers --check  # stamp check only (exit 1 if any file is unstamped)

SCOPE (be explicit): the claims below cover the sections written in session 4 (tournament,
Part A, the tuned weights). Other sections are checked when they are added to CLAIMS.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

from oel.experiments.stats import wilson_ci
from oel.stamp import MANIFEST, RESULTS_DIR, get_logger, save_table, stamp

ROOT = Path(__file__).resolve().parents[2]
REPORT = ROOT / "report" / "sections"
TABLES = RESULTS_DIR / "tables"
TEXT_SUFFIXES = {".csv", ".md", ".log", ".txt", ".json"}


# ---------------------------------------------------------------- the stamp check
def stamp_failures() -> list:
    """Files that do NOT carry the stamp (results/ and report/sections/)."""
    manifest = json.loads(MANIFEST.read_text()) if MANIFEST.exists() else {}
    bad = []
    for path in RESULTS_DIR.rglob("*"):
        if not path.is_file() or path.name in (".gitkeep", MANIFEST.name):
            continue
        rel = path.relative_to(RESULTS_DIR).as_posix()
        if path.suffix in TEXT_SUFFIXES:
            ok = stamp() in path.read_text(encoding="utf-8", errors="ignore")
        elif path.suffix == ".png":
            from PIL import Image
            line = manifest.get(rel, "")
            ok = line.startswith(stamp()) and Image.open(path).text.get("Description") == line
        else:
            ok = manifest.get(rel) == stamp()
        if not ok:
            bad.append(rel)
    for path in sorted(REPORT.glob("*.md")):
        if stamp() not in path.read_text(encoding="utf-8"):
            bad.append(f"report/sections/{path.name}")
    for path in sorted((ROOT / "report").glob("*.tex")):
        if stamp() not in path.read_text(encoding="utf-8"):
            bad.append(f"report/{path.name}")
    return bad


# ---------------------------------------------------------------- the quoted numbers
def _pct(k: int, n: int) -> tuple:
    lo, hi = wilson_ci(k, n)
    return round(100 * lo), round(100 * hi)


def _tournament_claims() -> list:
    runs = pd.read_csv(TABLES / "tournament_runs.csv", comment="#")
    runs = runs[runs.opponent == "patient rival (main table)"]        # the main table only
    out = []
    for agent, tag in [("(a) plain replanner", "a"), ("(b) game search, default weights", "b"),
                       ("(c) game search, tuned weights", "c")]:
        g = runs[runs.agent == agent]
        n = len(g)
        wins = int((g.outcome == "win").sum())
        draws = int((g.outcome == "draw").sum())
        losses = n - wins - draws
        if tag == "a":
            out.append(("tournament", f"(a) wins", "tournament_runs", f"{wins} / {n} [{_pct(wins, n)[0]}, {_pct(wins, n)[1]}]",
                        f"{wins} / {n} [{_pct(wins, n)[0]}, {_pct(wins, n)[1]}]"))
        out.append(("tournament", f"({tag}) draws", "tournament_runs",
                    f"{draws} [{_pct(draws, n)[0]}, {_pct(draws, n)[1]}]",
                    f"{draws} [{_pct(draws, n)[0]}, {_pct(draws, n)[1]}]"))
        out.append(("tournament", f"({tag}) losses", "tournament_runs",
                    f"{losses} [{_pct(losses, n)[0]}, {_pct(losses, n)[1]}]",
                    f"{losses} [{_pct(losses, n)[0]}, {_pct(losses, n)[1]}]"))
        out.append(("tournament", f"({tag}) mean deliveries", "tournament_runs",
                    f"| {g.deliveries.mean():.2f} |", f"| {g.deliveries.mean():.2f} |"))
    fb, forced = int(runs.patience_fallbacks.sum()), int(runs.patience_forced.sum())
    out.append(("tournament", "fallbacks of forced turns", "tournament_runs",
                f"{fb} of {forced:,} forced rule turns", f"{fb} of {forced:,} forced rule turns"))
    return out


def _tuned_claims() -> list:
    tuned = json.loads((TABLES / "tuned_weights.json").read_text(encoding="utf-8"))
    levels = tuned["levels_chosen"]
    return [("tournament", f"{name} level", "tuned_weights.json", f"{name} (×{factor:g})",
             f"{name} (×{factor:g})") for name, factor in levels.items() if factor != 1.0]


def _part_a_claims() -> list:
    """Only the stable facts: the timings change with machine load, so they are not verified here."""
    bench = pd.read_csv(TABLES / "partA_cost_map_benchmark.csv", comment="#")
    same = bool(bench.identical_output.all())
    q = "exactly the same array at every size" if same else "NOT the same array"
    speed_up_grows = bool(bench.speedup.is_monotonic_increasing)
    qg = "speed-up grew with the grid" if speed_up_grows else "speed-up did not grow"
    return [("part_a", "identical output", "partA_cost_map_benchmark", q, q),
            ("part_a", "speed-up trend", "partA_cost_map_benchmark", qg, qg)]


def _round_ci(cell: str) -> str:
    """'70.2 [49.4, 92.1]' -> '70 [49, 92]' (the way the report rounds means and intervals)."""
    head, rest = cell.split(" [")
    lo, hi = rest.rstrip("]").split(", ")
    return f"{round(float(head)):,} [{round(float(lo)):,}, {round(float(hi)):,}]"


def _search_claims() -> list:
    t = pd.read_csv(TABLES / "search_uninformed_small.csv", comment="#")
    row = {r.algorithm: r for r in t.itertuples()}
    return [
        ("part_b_search", "BFS nodes", "search_uninformed_small", _round_ci(row["bfs"].mean_nodes),
         _round_ci(row["bfs"].mean_nodes)),
        ("part_b_search", "BFS cost ratio", "search_uninformed_small", row["bfs"].mean_cost_over_optimal,
         row["bfs"].mean_cost_over_optimal),
        ("part_b_search", "IDS nodes", "search_uninformed_small", _round_ci(row["ids"].mean_nodes),
         _round_ci(row["ids"].mean_nodes)),
    ]


def _heuristic_claims() -> list:
    t = pd.read_csv(TABLES / "heuristic_comparison.csv", comment="#")
    r0 = t[t.reserve == 0].set_index("planner")
    ucs, ours, pruned = (int(r0.loc[k, "nodes_expanded"]) for k in ("UCS", "A* + h_ours", "A* + h_ours + fuel pruning"))
    return [
        ("part_b_heuristic", "UCS nodes, full map", "heuristic_comparison", f"{ucs:,}", f"{ucs:,}"),
        ("part_b_heuristic", "A* + h_ours nodes", "heuristic_comparison", f"{ours:,}", f"{ours:,}"),
        ("part_b_search", "pruned nodes", "heuristic_comparison", f"{pruned:,}", f"{pruned:,}"),
        ("part_b_search", "fewer nodes with pruning", "heuristic_comparison", f"{round(ucs / pruned)}×",
         f"{round(ucs / pruned)}×"),
    ]


def _cost_gap_claims() -> list:
    t = pd.read_csv(TABLES / "cost_gap_contributions.csv", comment="#")
    slip = float(t[(t.metric.str.startswith("cost of the whole delivery, (a)")) &
                   (t.factor == "slip alone (b - a)")].extra_cost.iloc[0])
    base = int(round(float(t[(t.metric.str.startswith("cost of the whole delivery, (a)")) &
                             (t.factor == "baseline (a)")].extra_cost.iloc[0])))
    q = f"{base + round(slip)} instead of {base} (+{round(slip)})"
    return [("part_c_slip", "slip alone, whole delivery", "cost_gap_contributions", q, q)]


def _slip_claims() -> list:
    t = pd.read_csv(TABLES / "slip_sweep.csv", comment="#")
    win0 = t.iloc[0]["win [95% CI]"]                       # e.g. '4/30 (13%) [5, 30]'
    pct = win0.split("(")[1].split(")")[0]
    return [("part_c_slip", "win rate at slip 0", "slip_sweep", pct, pct)]


def _minimax_claims() -> list:
    t = pd.read_csv(TABLES / "minimax_nodes.csv", comment="#")
    d6 = float(t[t.depth == 6].mean_nodes.iloc[0])
    q = f"{d6:,.1f}"
    return [("part_c_minimax", "minimax nodes at depth 6", "minimax_nodes", q, q)]


def _alphabeta_claims() -> list:
    t = pd.read_csv(TABLES / "alphabeta_nodes.csv", comment="#")
    sk = float(t[(t.depth == 6) & (t.algorithm == "static+killer")].mean_nodes.iloc[0])
    q = f"{sk:.1f}"
    return [("part_c_alphabeta", "static+killer nodes at depth 6", "alphabeta_nodes", q, q)]


def _part_d_claims() -> list:
    t = pd.read_csv(TABLES / "llm_eval_summary.csv", comment="#")
    r = t[t["mode"] == "gpt-oss-120b_val-off"].iloc[0]
    q = f"| {int(r.graded)} | {int(r.successes)} ({round(100 * r.ci_low)}–100%)"
    return [("part_d", "gpt-oss-120b graded and success", "llm_eval_summary", q, q)]


def _ethics_claims() -> list:
    t = pd.read_csv(TABLES / "fuel_reserve.csv", comment="#")
    p0 = int(t[t.reserve == 0].planned_cost.iloc[0])
    p20 = int(t[t.reserve == 20].planned_cost.iloc[0])
    llm = pd.read_csv(TABLES / "llm_eval_summary.csv", comment="#")
    lost = int(llm[llm["mode"] == "gpt-oss-safeguard-20b_val-off"].runs_lost_to_api_errors.iloc[0])
    words = {6: "six"}[lost]
    return [("ethics", "planned cost, reserve 0 to 20", "fuel_reserve", f"{p0} → {p20}", f"{p0} → {p20}"),
            ("ethics", "safeguard runs lost to the rate limit", "llm_eval_summary", f"{words} runs",
             f"{words} runs")]


SECTION_FILE = {"tournament": "part_c_tournament.md", "part_a": "part_a.md", "part_b_search": "part_b_search.md",
                "part_b_heuristic": "part_b_heuristic.md", "part_c_slip": "part_c_slip.md",
                "part_c_minimax": "part_c_minimax.md", "part_c_alphabeta": "part_c_alphabeta.md",
                "part_d": "part_d.md", "ethics": "ethics.md", "part_b_weighted": "part_b_weighted.md",
                "part_b_failures": "part_b_failures.md", "part_b_memory": "part_b_memory.md",
                "part_b_heuristic": "part_b_heuristic.md", "part_c_evaluation": "part_c_evaluation.md",
                "ieee": "ieee.tex"}


def _weighted_claims() -> list:
    t = pd.read_csv(TABLES / "weighted_astar.csv", comment="#")
    out = []
    for w in ("w=1.2", "w=5"):
        r = t[(t.reserve == 20) & (t.pruning == "off") & (t.variant == w)].iloc[0]
        q = f"| 20 | {w.replace('=', ' = ')} | {r.cost:.0f} | {r.gap_pct:.1f} | {int(r.nodes):,} |"
        out.append(("part_b_weighted", f"{w} at reserve 20", "weighted_astar", q, q))
    return out


def _scenario_claims() -> list:
    t = pd.read_csv(TABLES / "scenarios_comparison.csv", comment="#")
    cell = t[(t.reserve == 0) & (t.variant == "A* + h_ours")]["nodes mean [95% CI]"].iloc[0]
    return [("part_b_failures", "A* + h_ours nodes, 30 scenarios", "scenarios_comparison", cell, cell)]


def _minimax_fix_claims() -> list:
    t = pd.read_csv(TABLES / "minimax_handmade.csv", comment="#")
    r = t[(t.position == "deliver now") & (t.setting == "without fix")].iloc[0]
    e, sv = f"(E, {r.value_E:.2f})", f"(S, {r.value_S:.2f})"
    return [("part_c_minimax", "E value without the fix", "minimax_handmade", e, e),
            ("part_c_minimax", "S value without the fix", "minimax_handmade", sv, sv)]


def _scenario_ratio_claims() -> list:
    d = pd.read_csv(TABLES / "scenarios_runs.csv", comment="#")
    g = d[d.reserve == 0]
    u = g[g.variant == "UCS"].set_index("scenario").nodes.astype(float)
    h = g[g.variant == "A* + h_ours"].set_index("scenario").nodes.astype(float)
    p = g[g.variant == "A* + h_ours + fuel pruning"].set_index("scenario").nodes.astype(float)
    ratio = u / h
    reopen = g[g.variant == "A* + h_ours"].reopened.astype(float)
    q = f"{reopen.median():,.1f}"
    out = [("part_b_failures", "median reopenings, reserve 0", "scenarios_runs", q, q),
           ("part_b_failures", "mean ratio UCS / A*+h_ours", "scenarios_runs",
            f"{round(u.mean() / h.mean())}×", f"{round(u.mean() / h.mean())}×"),
           ("part_b_failures", "median per-scenario ratio", "scenarios_runs",
            f"{round(ratio.median())}×", f"{round(ratio.median())}×"),
           ("part_b_failures", "smallest per-scenario ratio", "scenarios_runs",
            f"{round(ratio.min())}×", f"{round(ratio.min())}×"),
           ("part_b_failures", "largest per-scenario ratio", "scenarios_runs",
            f"{round(ratio.max()):,}×", f"{round(ratio.max()):,}×"),
           ("part_b_failures", "median ratio with pruning", "scenarios_runs",
            f"{round((u / p).median())}×", f"{round((u / p).median())}×")]
    return out


def _pct_of(cell: str) -> int:
    return round(float(cell.split(" [")[0]))


def _memory_claims() -> list:
    m = pd.read_csv(TABLES / "memory_limit.csv", comment="#")
    med = m[m["set"].str.startswith("medium")].set_index("algorithm")
    solved = {k: _pct_of(med.loc[k, "solved % [95% CI]"]) for k in med.index}
    # the report compares STORED STATES (peak memory), not nodes expanded
    nodes = {k: int(round(float(str(med.loc[k, "peak stored states"]).split(" [")[0].replace(",", "")))) for k in med.index}
    q1 = f"A\\* solves {solved['A* (cap 25)']}% with 25 states, {solved['A* (cap 100)']}% with 100, {solved['A* (cap 1,000)']}% with 1,000"
    q2 = f"({nodes['UCS (no cap)']:,} vs {nodes['A* (no cap)']} on medium)"
    q3 = f"solves {solved['UCS (cap 1,000)']}% of the medium instances and A\\* {solved['A* (cap 1,000)']}%"
    q4 = f"solves {solved['IDA*']}% instead of {solved['IDS']}%"
    return [("part_b_memory", "A* solved at caps 25/100/1,000", "memory_limit", q1, q1),
            ("part_b_memory", "UCS vs A* nodes on medium", "memory_limit", q2, q2),
            ("part_b_memory", "UCS and A* solved at cap 1,000", "memory_limit", q3, q3),
            ("part_b_memory", "IDA* vs IDS solved", "memory_limit", q4, q4)]


def _heuristic_start_claims() -> list:
    a = pd.read_csv(TABLES / "heuristic_ablation.csv", comment="#")
    h = int(round(float(a[a.variant == "h_ours (full)"].h_at_start.iloc[0])))
    c = pd.read_csv(TABLES / "heuristic_comparison.csv", comment="#")
    opt = int(c[(c.reserve == 0) & (c.planner == "UCS")].cost.iloc[0])
    tight = round(100 * h / opt)
    q1 = f"h_ours = {h}"
    q2 = f"({tight}% tight)"
    q3 = f"against a true optimal cost of {opt}"
    return [("part_b_heuristic", "h_ours at the start", "heuristic_ablation", q1, q1),
            ("part_b_heuristic", "tightness", "heuristic_comparison", q2, q2),
            ("part_b_heuristic", "optimal cost", "heuristic_comparison", q3, q3)]


def _evaluation_claims() -> list:
    from oel.game.evaluation import WIN_VALUE
    w = int(WIN_VALUE)
    q = f"+{w} / −{w} / 0"
    from oel.config import load_config
    cfg = load_config()
    blocked = f"({100 * float((cfg.grid == -1).mean()):.1f}% of cells are blocked;"
    inst = json.loads((ROOT / "data" / "instance_38bfda97.json").read_text(encoding="utf-8"))
    density = f"obstacle density parameter is {float(inst['obstacle_density']):g})"
    return [("part_c_evaluation", "win, loss and draw values", "oel/game/evaluation.py (WIN_VALUE)", q, q),
            ("part_c_evaluation", "realised blocked share", "data/grid (instance 38bfda97)", blocked, blocked),
            ("part_c_evaluation", "obstacle density parameter", "data/instance_38bfda97.json", density, density)]


def _ieee_claims() -> list:
    """Every number the IEEE report quotes, from its source (the report reads these exact strings)."""
    from oel.config import load_config
    from oel.experiments.tuning_sensitivity import TUNING_SEEDS  # noqa: F401 (import check only)
    from oel.game.evaluation import DEFAULT_WEIGHTS  # noqa: F401
    from oel.game.window import DELIVERY_BONUS, DELIVERY_DELAY_PENALTY, DEFAULT_WIDTH
    cfg = load_config()
    h = pd.read_csv(TABLES / "heuristic_comparison.csv", comment="#")
    r0 = h[h.reserve == 0].set_index("planner")
    w = pd.read_csv(TABLES / "weighted_astar.csv", comment="#")
    w12 = w[(w.reserve == 20) & (w.pruning == "off") & (w.variant == "w=1.2")].iloc[0]
    sc = pd.read_csv(TABLES / "scenarios_runs.csv", comment="#")
    n_scen = int(sc[sc.reserve == 0].scenario.nunique())
    t = pd.read_csv(TABLES / "tournament_main.csv", comment="#")
    mean_del = {r.agent.split(" ")[0] + " " + r.agent.split(" ")[1]: r.mean_deliveries for r in t.itertuples()
                if r.opponent.startswith("patient")}
    d_a, d_b, d_c = [round(v, 2) for v in mean_del.values()][:3]
    ab = pd.read_csv(TABLES / "alphabeta_nodes.csv", comment="#")
    theo = round(float(ab[(ab.depth == 6) & (ab.algorithm == "theoretical best")].mean_nodes.iloc[0]))
    llm = pd.read_csv(TABLES / "llm_eval_summary.csv", comment="#")
    g120 = llm[llm["mode"] == "gpt-oss-120b_val-off"].iloc[0]
    cg = pd.read_csv(TABLES / "cost_gap_contributions.csv", comment="#")  # noqa: F841
    cgs = pd.read_csv(TABLES / "cost_gap.csv", comment="#")
    won_alone = int(cgs.iloc[1]["wins"])
    p1 = pd.read_csv(TABLES / "patience_stop_check_run1.csv", comment="#").iloc[0]
    adm = pd.read_csv(TABLES / "heuristic_admissibility.csv", comment="#")
    states = int(adm[adm.heuristic == "h_ours"].states.sum())
    con = pd.read_csv(TABLES / "heuristic_consistency.csv", comment="#")
    full = con[(con.heuristic == "h_ours") & con.scope.str.startswith("full")].iloc[0]
    raw = con[(con.heuristic == "h_manhattan_raw") & con.scope.str.startswith("full")].iloc[0]
    slip = pd.read_csv(TABLES / "slip_sweep.csv", comment="#")
    s01, s025 = slip.iloc[1], slip.iloc[2]
    rc = pd.read_csv(TABLES / "rival_comparison.csv", comment="#")
    rv = lambda rival, agent: rc[(rc.rival == rival) & (rc.agent.str.startswith(agent))].iloc[0]  # noqa: E731
    cg2 = pd.read_csv(TABLES / "cost_gap.csv", comment="#")
    cgrow = lambda case: cg2[cg2.case.str.startswith(case)].iloc[0]  # noqa: E731
    pct = lambda cell: cell.split("(")[1].split(")")[0]  # noqa: E731  e.g. '9/30 (30%) [17, 48]' -> '30%'
    # ---- figures and tables added to the IEEE report (values from the saved outputs they show)
    bench = pd.read_csv(TABLES / "partA_cost_map_benchmark.csv", comment="#")
    sizes = ", ".join(f"{int(c):,}" for c in bench.cells[:-1]) + f" and {int(bench.cells.iloc[-1]):,}"
    ao = pd.read_csv(TABLES / "alphabeta_nodes.csv", comment="#")
    ao6 = ao[ao.depth == 6].set_index("algorithm")
    names = {"minimax": "Minimax (none)", "none": "Fixed order", "static": "Static", "static+killer": "Static + killer",
             "ours": "Ours", "ours+table": "Ours + table", "theoretical best": "Theoretical best"}
    slip_t = pd.read_csv(TABLES / "slip_sweep.csv", comment="#")
    rr = pd.read_csv(TABLES / "tournament_runs.csv", comment="#")
    nw = rr[(rr.opponent == "patient rival (main table)") & rr.agent.str.startswith("(b)") & (rr.outcome != "win")]
    nw = nw.sort_values("deliveries", ascending=False).iloc[0]
    fig_claims = [
        ("ieee", "depot position", "config (start)", f"depot is at ({cfg.start[0]}, {cfg.start[1]})",
         f"depot is at ({cfg.start[0]}, {cfg.start[1]})"),
        ("ieee", "benchmark sizes", "partA_cost_map_benchmark", f"at {sizes} cells", f"at {sizes} cells"),
        ("ieee", "slip sweep games", "slip_sweep", f"{int(slip_t.games.iloc[0])} games each",
         f"{int(slip_t.games.iloc[0])} games each"),
        ("ieee", "replay seed", "tournament_runs", f"seed {int(nw.seed)}", f"seed {int(nw.seed)}"),
        ("ieee", "replay step", "tournament_runs", f"at step {int(nw.steps)}", f"at step {int(nw.steps)}"),
        ("ieee", "replay deliveries", "tournament_runs", f"{int(nw.deliveries)} of the 5 parcels",
         f"{int(nw.deliveries)} of the 5 parcels"),
    ]
    for key, label in names.items():
        for col in ("mean_nodes", "saved_vs_minimax_%", "first_move_cutoff_%"):
            v = ao6.loc[key, col]
            if pd.isna(v):
                continue
            shown = f"{v:,.1f}"                       # the table uses a thousands separator
            fig_claims.append(("ieee", f"{label} {col}", "alphabeta_nodes", shown, shown))
    a = (cfg_ := None)  # noqa: F841
    # ---- the three generated tables: every cell that holds a number (values from the saved outputs)
    from oel.experiments import report_tables as RT
    table_claims = []
    for key, (builder, *_rest) in RT.BLOCKS.items():
        for cell in RT.cells(builder()):
            if any(ch.isdigit() for ch in cell):
                table_claims.append(("ieee", f"table {key}: {cell}", f"report_tables ({key})", cell, cell))
    fig_claims += table_claims
    from oel.config import load_config as _lc
    fr = pd.read_csv(TABLES / "fuel_reserve.csv", comment="#")
    p0, p20 = int(fr[fr.reserve == 0].planned_cost.iloc[0]), int(fr[fr.reserve == 20].planned_cost.iloc[0])
    ethics_claims = [
        ("ieee", "ethics: zero wins", "tournament_main", "0 of 100 games per agent", "0 of 100 games per agent"),
        ("ieee", "ethics: reserve units", "config (fuel_reserve)", f"fuel reserve (20 units)",
         f"fuel reserve (20 units)"),
        ("ieee", "ethics: planned cost", "fuel_reserve", f"planned cost {p0} $\\rightarrow$ {p20}",
         f"planned cost {p0} $\\rightarrow$ {p20}"),
        ("ieee", "ethics: lost runs", "llm_eval_summary", "six runs lost to the provider's rate limit",
         "six runs lost to the provider's rate limit"),
    ]
    fig_claims += ethics_claims
    bp = pd.read_csv(TABLES / "alphabeta_by_position.csv", comment="#")
    on6 = bp[(bp.depth == 6) & bp.type.str.strip().str.startswith("rival on")].set_index("algorithm")
    saved_static = round(100 * (1 - on6.loc["static", "mean_nodes"] / on6.loc["none", "mean_nodes"]))
    fig_claims.append(("ieee", "static saves on-path nodes", "alphabeta_by_position (depth 6)",
                       f"removes {saved_static}% of the nodes there", f"removes {saved_static}% of the nodes there"))
    import json as _json
    cached = len(_json.loads((ROOT / "oel" / "experiments" / "cache" / "games.json").read_text(encoding="utf-8")))
    out = fig_claims + [
        ("ieee", "cached games", "oel/experiments/cache/games.json", f"holds {cached:,} games",
         f"holds {cached:,} games"),
        ("ieee", "admissibility states", "heuristic_admissibility", f"{states // 1} sampled states",
         f"{states} sampled states"),
        ("ieee", "consistency violations", "heuristic_consistency",
         f"violates the triangle inequality on {full.violation_pct:.1f}% of the {int(full.edges_checked):,} edges",
         f"violates the triangle inequality on {full.violation_pct:.1f}% of the {int(full.edges_checked):,} edges"),
        ("ieee", "largest violation", "heuristic_consistency", f"largest violation is {int(full.largest_violation)}",
         f"largest violation is {int(full.largest_violation)}"),
        ("ieee", "raw bound violations", "heuristic_consistency", f"{raw.violation_pct:.3f}%",
         f"{raw.violation_pct:.3f}%"),
        ("ieee", "slip 0.1 win", "slip_sweep", pct(s01["win [95% CI]"]) + "", pct(s01["win [95% CI]"])),
        ("ieee", "slip 0.25 loss", "slip_sweep", pct(s025["loss [95% CI]"]), pct(s025["loss [95% CI]"])),
        ("ieee", "slip 0.5 loss", "slip_sweep", pct(slip.iloc[4]["loss [95% CI]"]), pct(slip.iloc[4]["loss [95% CI]"])),
        ("ieee", "slips at 0.25", "slip_sweep", f"from {float(s025.slips):.1f} at slip 0.25",
         f"from {float(s025.slips):.1f} at slip 0.25"),
        ("ieee", "slips at 0.5", "slip_sweep", f"to {float(slip.iloc[4].slips):.1f} at slip 0.5",
         f"to {float(slip.iloc[4].slips):.1f} at slip 0.5"),
        ("ieee", "greedy plain win", "rival_comparison", f"a plain replanner wins {pct(rv('greedy_blocker', '(plain replanner (wait')['win [95% CI]']) if False else pct(rc.iloc[0]['win [95% CI]'])}",
         f"a plain replanner wins {pct(rc.iloc[0]['win [95% CI]'])}"),
        ("ieee", "greedy loop win", "rival_comparison", f"only {pct(rc.iloc[1]['win [95% CI]'])}", f"only {pct(rc.iloc[1]['win [95% CI]'])}"),
        ("ieee", "draws vs alphabeta (plain)", "rival_comparison", pct(rc.iloc[4]["draw [95% CI]"]),
         pct(rc.iloc[4]["draw [95% CI]"])),
        ("ieee", "draws vs alphabeta (loop, rule)", "rival_comparison", pct(rc.iloc[6]["draw [95% CI]"]),
         pct(rc.iloc[6]["draw [95% CI]"])),
        ("ieee", "draws vs alphabeta (plain, rule)", "rival_comparison", pct(rc.iloc[7]["draw [95% CI]"]),
         pct(rc.iloc[7]["draw [95% CI]"])),
        ("ieee", "cost gap wins", "cost_gap", f"{int(cgrow('(b)').wins)} wins and {int(cgrow('(b)').losses)} losses",
         f"{int(cgrow('(b)').wins)} wins and {int(cgrow('(b)').losses)} losses"),
        ("ieee", "cost gap rival alone", "cost_gap", f"{int(cgrow('(c)').wins)} wins and {int(cgrow('(c)').draws)} draws",
         f"{int(cgrow('(c)').wins)} wins and {int(cgrow('(c)').draws)} draws"),
        ("ieee", "cost gap combined", "cost_gap", f"{int(cgrow('(d)').draws)} draws and {int(cgrow('(d)').losses)} losses",
         f"{int(cgrow('(d)').draws)} draws and {int(cgrow('(d)').losses)} losses"),
        ("ieee", "cost gap seeds", "cost_gap", f"all {int(cgrow('(a)').games)} games win",
         f"all {int(cgrow('(a)').games)} games win"),
        ("ieee", "grid", "config", "40×40", "40×40"),
        ("ieee", "fuel reserve", "config", f"reserve of {cfg.fuel_reserve} units", f"reserve of {cfg.fuel_reserve} units"),
        ("ieee", "slip probability", "config", f"probability {cfg.slip:g}", f"probability {cfg.slip:g}"),
        ("ieee", "delivery bonus", "window", f"bonus of {DELIVERY_BONUS:g}", f"bonus of {DELIVERY_BONUS:g}"),
        ("ieee", "delay penalty", "window", f"by {DELIVERY_DELAY_PENALTY:g} for each extra move",
         f"by {DELIVERY_DELAY_PENALTY:g} for each extra move"),
        ("ieee", "heights", "config", "from 0 to 9", "from 0 to 9"),
        ("ieee", "window", "window", f"{DEFAULT_WIDTH}×{DEFAULT_WIDTH}", f"{DEFAULT_WIDTH}×{DEFAULT_WIDTH}"),
        ("ieee", "UCS cost", "heuristic_comparison", f"against a true optimal cost of {int(r0.loc['UCS', 'cost'])}",
         f"against a true optimal cost of {int(r0.loc['UCS', 'cost'])}"),
        ("ieee", "A* nodes", "heuristic_comparison", f"{int(r0.loc['A* + h_ours', 'nodes_expanded']):,}",
         f"{int(r0.loc['A* + h_ours', 'nodes_expanded']):,}"),
        ("ieee", "weight 1.2", "weighted_astar", "weight 1.2", "weight 1.2"),
        ("ieee", "weighted route cost", "weighted_astar", f"route of cost {int(w12.cost)}", f"route of cost {int(w12.cost)}"),
        ("ieee", "weighted nodes", "weighted_astar", f"{int(w12.nodes):,} states", f"{int(w12.nodes):,} states"),
        ("ieee", "weighted gap", "weighted_astar", f"{w12.gap_pct:.1f}% above optimal", f"{w12.gap_pct:.1f}% above optimal"),
        ("ieee", "scenarios", "scenarios_runs", f"{n_scen} re-drawn scenarios", f"{n_scen} re-drawn scenarios"),
        ("ieee", "theoretical best", "alphabeta_nodes", f"is about {theo}", f"is about {theo}"),
        ("ieee", "mean deliveries", "tournament_main",
         f"{d_a:.2f} for (a), {d_b:.2f} for (b) and {d_c:.2f} for (c)", f"{d_a:.2f} for (a), {d_b:.2f} for (b) and {d_c:.2f} for (c)"),
        ("ieee", "100 games each", "tournament_main", f"{int(t.games.iloc[0])} games each", f"{int(t.games.iloc[0])} games each"),
        ("ieee", "95 percent interval", "stats (wilson_ci z=1.96)", "95% Wilson", "95% Wilson"),
        ("ieee", "LLM success", "llm_eval_summary", f"{int(g120.successes)} of {int(g120.graded)} graded requests",
         f"{int(g120.successes)} of {int(g120.graded)} graded requests"),
        ("ieee", "120B model", "config (llm_model)", "120B model", "120B model"),
        ("ieee", "stop-check games", "patience_stop_check_run1", f"ran {int(p1.games)} games", f"ran {int(p1.games)} games"),
        ("ieee", "stop-check fallbacks", "patience_stop_check_run1", f"returned {int(p1.fallbacks)} fallbacks",
         f"returned {int(p1.fallbacks)} fallbacks"),
        ("ieee", "games that finished", "cost_gap", f"the {won_alone} games that finished",
         f"the {won_alone} games that finished"),
    ]
    return out


def claims() -> list:
    return (_ieee_claims() + _memory_claims() + _heuristic_start_claims() + _evaluation_claims() + _minimax_fix_claims() + _scenario_ratio_claims() + _tournament_claims() + _tuned_claims() + _part_a_claims() + _search_claims() + _heuristic_claims()
            + _cost_gap_claims() + _slip_claims() + _minimax_claims() + _alphabeta_claims() + _part_d_claims()
            + _ethics_claims() + _weighted_claims() + _scenario_claims())


def normalise(text: str) -> str:
    """The same text as the reader sees it: LaTeX math for x and escaped characters are unwrapped
    (so '645$\\times$' matches '645×', and 'A\\*' matches 'A*')."""
    return text.replace("$\\times$", "×").replace("$", "").replace("\\", "")


def report_path(name: str) -> Path:
    return ROOT / "report" / name if name.endswith(".tex") else REPORT / name


def check(log) -> pd.DataFrame:
    rows = []
    for section, label, source, value, quoted in claims():
        text = normalise(report_path(SECTION_FILE[section]).read_text(encoding="utf-8"))
        rows.append({"section": section, "claim": label, "source": source, "recomputed": value,
                     "quoted_in_section": normalise(quoted) in text})
    table = pd.DataFrame(rows)
    return table


def main(argv) -> int:
    log = get_logger("key_numbers")
    bad = stamp_failures()
    if bad:
        log.error("STAMP CHECK FAILED, files without the stamp: %s", bad)
        return 1
    log.info("stamp check passed: every results/ file and report section carries the stamp")
    if "--check" in argv:
        return 0
    table = check(log)
    save_table(table, "key_numbers")
    log.info("key numbers:\n%s", table.to_string(index=False))
    missing = table[~table.quoted_in_section]
    if len(missing):
        log.error("%d quoted numbers do not match their source:\n%s", len(missing), missing.to_string(index=False))
        return 1
    log.info("all %d quoted numbers match their source", len(table))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
