"""The three report tables (cost gap, rival comparison, validator fault injection), built from the saved
CSV outputs. The same cell strings are checked by key_numbers.py against report/ieee.tex.

    python -m oel.experiments.report_tables      # writes report/tables/*.tex and fills the markers in ieee.tex
"""
from __future__ import annotations

import re
from pathlib import Path

import pandas as pd

from oel.config import RESULTS_DIR

ROOT = Path(__file__).resolve().parents[2]
REPORT = ROOT / "report"
TABLES = RESULTS_DIR / "tables"
MARK = re.compile(r"%%TABLE:(\w+)%%.*?%%END%%", re.S)


def _latex_escape(text: str) -> str:
    return text.replace("&", r"\&").replace("%", r"\%").replace("_", r"\_")


def cost_gap_rows() -> list:
    c = pd.read_csv(TABLES / "cost_gap.csv", comment="#")
    head = ["Case", "Wins", "Draws", "Losses", "First-delivery cost"]
    rows = []
    first = [col for col in c.columns if col.startswith("cost to the first delivery")][0]
    for _, r in c.iterrows():
        rows.append([r["case"], str(int(r["wins"])), str(int(r["draws"])), str(int(r["losses"])),
                     f"{float(r[first]):.1f}"])
    return [head] + rows


def rival_rows() -> list:
    t = pd.read_csv(TABLES / "tournament_main.csv", comment="#")
    head = ["Opponent", "Agent", "Win", "Draw", "Loss"]
    rows = []
    for r in t.itertuples():
        opp = "patient" if r.opponent.startswith("patient") else "unconstrained"
        agent = r.agent.split(") ", 1)[0] + ")"
        agent = {"(a)": "(a) plain replanner", "(b)": "(b) game search", "(c)": "(c) tuned"}[agent]

        def cell(text: str) -> str:
            # '48/100 (48%) [38, 58]' -> '48 [38, 58]'; '0/100 (0%) [0, 4]' -> '0 / 100 [0, 4]'
            k, rest = text.split("/", 1)
            n = rest.split(" ")[0]
            lo_hi = text[text.index("["):]
            return f"{int(k)} / {int(n)} {lo_hi}" if int(k) == 0 else f"{int(k)} {lo_hi}"

        rows.append([opp, agent, cell(r.win), cell(r.draw), cell(r.loss)])
    return [head] + rows


def fault_rows() -> list:
    v = pd.read_csv(TABLES / "validator_fault_injection.csv", comment="#")
    head = ["Fault type", "Caught / total"]
    rows = []
    for r in v[v.fault != "ALL"].itertuples():
        caught = round(r.calls * r.with_val_caught_pct / 100)
        rows.append([r.fault.replace("_", " "), f"{caught}/{int(r.calls)}"])
    total = v[v.fault == "ALL"].iloc[0]
    rows.append(["all types", f"{round(total.calls * total.with_val_caught_pct / 100)}/{int(total.calls)}"])
    return [head] + rows


def latex(rows: list, caption: str, label: str, widths: str, star: bool = False) -> str:
    env = "table*" if star else "table"
    width = "\\textwidth" if star else "\\columnwidth"      # scale to the column so nothing runs past it
    lines = [f"\\begin{{{env}}}[t]", "\\caption{" + caption + "}", f"\\label{{{label}}}", "\\centering",
             "\\footnotesize", f"\\resizebox{{{width}}}{{!}}{{%", "\\begin{tabular}{" + widths + "}", "\\hline"]
    lines.append(" & ".join(_latex_escape(c) for c in rows[0]) + "\\\\")
    lines.append("\\hline")
    for row in rows[1:]:
        lines.append(" & ".join(_latex_escape(c) for c in row) + "\\\\")
    lines += ["\\hline", "\\end{tabular}}", f"\\end{{{env}}}"]
    return "\n".join(lines)


def _csv_rows(name: str, head_from_file=True) -> list:
    df = pd.read_csv(TABLES / f"{name}.csv", comment="#")
    return [list(df.columns)] + [[str(v) for v in row] for row in df.itertuples(index=False)]


def peas_rows() -> list:
    return _csv_rows("partA_peas")


def environment_rows() -> list:
    return _csv_rows("partA_environment")


def agent_rows() -> list:
    return _csv_rows("partA_agent_type")


def model_rows() -> list:
    v = pd.read_csv(TABLES / "llm_eval_summary.csv", comment="#")
    names = {"gpt-oss-120b_val-off": "gpt-oss-120b", "gpt-oss-20b_val-off": "gpt-oss-20b",
             "gpt-oss-safeguard-20b_val-off": "gpt-oss-safeguard-20b"}
    head = ["Model", "Graded / successes", "Tool calls per request", "Lost to rate limit"]
    rows = [head]
    for key, name in names.items():
        r = v[v["mode"] == key].iloc[0]
        rows.append([name, f"{int(r.graded)} / {int(r.successes)}", f"{float(r.mean_tool_calls):.2f}",
                     str(int(r.runs_lost_to_api_errors))])
    return rows


def patience_rows() -> list:
    head = ["Run", "Games", "Wins", "Draws", "Losses", "Forced turns", "Fallbacks"]
    rows = [head]
    for label, name in [("run 1 (walk bug present)", "patience_stop_check_run1"),
                        ("run 2 (walk fixed)", "patience_stop_check_run2")]:
        r = pd.read_csv(TABLES / f"{name}.csv", comment="#").iloc[0]
        forced = int(r.forced_turns)
        rows.append([label, str(int(r.games)), str(int(r.wins)), str(int(r.draws)), str(int(r.losses)),
                     str(forced), str(int(r.fallbacks))])
    return rows


def runtime_rows() -> list:
    """Part B runtime and peak memory at reserve 0, exactly as saved in heuristic_comparison.csv."""
    h = pd.read_csv(TABLES / "heuristic_comparison.csv", comment="#")
    keep = ["UCS", "A* + h_manhattan", "A* + h_farthest", "A* + h_mst", "A* + h_ours", "Greedy + h_ours",
            "A* + h_ours + fuel pruning"]
    rows = [["Planner", "Runtime (s)", "Peak memory (MB)"]]
    for name in keep:
        r = h[(h.reserve == 0) & (h.planner == name)].iloc[0]
        rows.append([name, str(r.runtime_s), str(r.peak_mem_mb)])
    return rows


BLOCKS = {
    "runtime": (runtime_rows, "Part B runtime and peak memory, reserve 0. Runtimes vary between runs. "
                "Stamped with the group names and the instance.", "tab:runtime", "lrr", False),
    "model": (model_rows, "Part D model comparison, validation off. Stamped with the group names and the instance.",
              "tab:model", "lccc", False),
    "patience": (patience_rows, "Patient-rival stop-check, 30 games: run 1 (walk bug) and run 2 (fixed). "
                 "Stamped with the group names and the instance.", "tab:patience", "lcccccc", False),
    "cost_gap": (cost_gap_rows, "Cost gap by case: 30 seeded games each, slip 0.25, patient rival. "
                 "Stamped with the group names and the instance.", "tab:costgap", "lrrrr", False),
    "rival": (rival_rows, "Tournament results against two blockers, 100 games per row, 95\\% Wilson intervals. "
              "Stamped with the group names and the instance.",
              "tab:rival", "llllll", True),
    "peas": (peas_rows, "PEAS description of the delivery agent: performance measure, environment, actuators and "
             "sensors. Stamped with the group names and the instance.", "tab:peas", "lp{4.6cm}p{3.6cm}", True),
    "environment": (environment_rows, "Environment classification of the delivery task. Stamped with the group "
                    "names and the instance.", "tab:env", "lll", True),
    "agent": (agent_rows, "Agent type: model-based, goal-based and utility-based components, and what each part "
              "of our agent is. Stamped with the group names and the instance.", "tab:agent", "lll", True),
    "faults": (fault_rows, "Validator fault injection: caught out of tested calls, per fault type. "
               "Stamped with the group names and the instance.", "tab:faults", "lc", False),
}


def cells(rows: list) -> list:
    return [c for row in rows[1:] for c in row]


if __name__ == "__main__":
    out_dir = REPORT / "tables"
    out_dir.mkdir(parents=True, exist_ok=True)
    text = (REPORT / "ieee.tex").read_text(encoding="utf-8")
    for key, (builder, caption, label, widths, star) in BLOCKS.items():
        block = latex(builder(), caption, label, widths, star)
        (out_dir / f"{key}.tex").write_text(block + "\n", encoding="utf-8")
        text = re.sub(rf"%%TABLE:{key}%%.*?%%END%%",
                      lambda m, b=block: f"%%TABLE:{key}%%\n{b}\n%%END%%", text, flags=re.S)
    (REPORT / "ieee.tex").write_text(text, encoding="utf-8")
    print("tables written:", ", ".join(BLOCKS))
