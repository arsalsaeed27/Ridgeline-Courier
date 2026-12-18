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
    head = ["Case", "Wins", "Draws", "Losses", "Cost to first delivery"]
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
    lines = [f"\\begin{{{env}}}[t]", "\\caption{" + caption + "}", f"\\label{{{label}}}", "\\centering",
             "\\footnotesize", "\\begin{tabular}{" + widths + "}", "\\hline"]
    lines.append(" & ".join(_latex_escape(c) for c in rows[0]) + "\\\\")
    lines.append("\\hline")
    for row in rows[1:]:
        lines.append(" & ".join(_latex_escape(c) for c in row) + "\\\\")
    lines += ["\\hline", "\\end{tabular}", f"\\end{{{env}}}"]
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
    head = ["Model", "Graded / successes", "Tool calls per request", "Runs lost to rate limit"]
    rows = [head]
    for key, name in names.items():
        r = v[v["mode"] == key].iloc[0]
        rows.append([name, f"{int(r.graded)} / {int(r.successes)}", f"{float(r.mean_tool_calls):.2f}",
                     str(int(r.runs_lost_to_api_errors))])
    return rows


def patience_rows() -> list:
    head = ["Run", "Games", "Wins", "Draws", "Losses", "Forced rule turns", "Fallbacks"]
    rows = [head]
    for label, name in [("run 1 (walk bug present)", "patience_stop_check_run1"),
                        ("run 2 (walk fixed)", "patience_stop_check_run2")]:
        r = pd.read_csv(TABLES / f"{name}.csv", comment="#").iloc[0]
        forced = int(r.forced_turns)
        rows.append([label, str(int(r.games)), str(int(r.wins)), str(int(r.draws)), str(int(r.losses)),
                     str(forced), str(int(r.fallbacks))])
    return rows


BLOCKS = {
    "model": (model_rows, "Part D model comparison, graded with validation off (validation on gives identical "
              "rows). Successes are graded requests that the model answered correctly; the last column counts "
              "runs lost to the provider's rate limit, which are not graded. Stamped with the group names and the instance.",
              "tab:model", "lccc", False),
    "patience": (patience_rows, "Patient-rival stop-check, 30 games with the same seeds, slip 0.25. Run 1 has the "
                 "walk-to-route bug; run 2 has it fixed. Fallbacks are forced rule turns on which the rule could not be "
                 "met. Stamped with the group names and the instance.", "tab:patience", "lcccccc", False),
    "cost_gap": (cost_gap_rows, "The cost gap by case: 30 seeded games each, slip 0.25 and the patient rival, "
                 "where a case is on or off. Cost is averaged over the seeds for which the first parcel is delivered. "
                 "Stamped with the group names and the instance.", "tab:costgap", "lrrrr", False),
    "rival": (rival_rows, "Plain replanner (a), game search with default weights (b) and game search with tuned "
              "weights (c), each against the patient blocker and the unconstrained blocker, 100 games per row, "
              "slip 0.25. Intervals are 95\\% Wilson, in percent. Stamped with the group names and the instance.",
              "tab:rival", "llllll", True),
    "peas": (peas_rows, "PEAS description of the delivery agent: performance measure, environment, actuators and "
             "sensors. Stamped with the group names and the instance.", "tab:peas", "lp{4.6cm}p{3.6cm}", True),
    "environment": (environment_rows, "Environment classification of the delivery task. Stamped with the group "
                    "names and the instance.", "tab:env", "lll", True),
    "agent": (agent_rows, "Agent type: model-based, goal-based and utility-based components, and what each part "
              "of our agent is. Stamped with the group names and the instance.", "tab:agent", "lll", True),
    "faults": (fault_rows, "Validator fault injection: 18 gold calls per fault type, corrupted in ten ways. "
               "Each cell is the number of corrupted calls the validator caught, out of the calls tested. "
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
