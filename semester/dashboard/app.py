"""Semester one-page dashboard (Task 4 part 4). Reads only the stamped result files below; runs nothing.

Run:  venv\\Scripts\\streamlit run semester/dashboard/app.py
"""
from __future__ import annotations

from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parents[2]
TABLES = ROOT / "semester" / "report" / "tables"
REQUESTS = ROOT / "semester" / "dispatcher" / "requests.md"
STAMP = ("Laiba Rehman (505099) | M. Arsal Saeed (506676) | Ali Salman Mustafa (534732) | "
         "M. Rayyan (534733) | instance 38bfda97")


def read(path):
    """The text of a result file, or a clear message if it is missing."""
    return path.read_text(encoding="utf-8") if path.exists() else f"(missing: {path.name})"


def dispatcher_section():
    """The dispatcher results part of requests.md (from its results heading on)."""
    text = read(REQUESTS)
    marker = "## Dispatcher results"
    return text[text.index(marker):] if marker in text else text


SECTIONS = [
    ("Task 4: daily simulation, 30 days (paired)", TABLES / "day30_results_v2.md",
     "With the frozen rival, CSP scheduling (C1) does not change the number of on-time deliveries and raises "
     "route cost; the risk-aware costs (C2) change neither on-time nor cost by an amount the intervals can detect."),
    ("Task 1: rival games (30 games, race rule)", TABLES / "rival_games_v2.md",
     "The rival won all 30 games under the race rule, so the result reflects route geometry as well as the "
     "search: a rival near the route reaches a cell ahead of the vehicle almost at once."),
    ("Task 2: fleet scheduling timing", TABLES / "csp_timing.md",
     "Neither method finds a schedule for the 43-parcel day, the 64-parcel scale-up or the 130-parcel stress "
     "instance within budget; the 130-parcel case is infeasible by the counting bound, the others are not proven."),
    ("Task 4: travel bound for the day", TABLES / "horizon_bound.md",
     "The 43 per-parcel trips need about 1.7 times the 4,000 units the five vehicles have in the horizon, even "
     "with the best split, so the day cannot fit the horizon."),
    ("Task 4: LLM dispatcher (10 requests + R9b)", REQUESTS,
     "The dispatcher ran with no rate-limit or model errors; the failures were mostly expectations written too "
     "strictly (a correct answer without a simulate step), plus one request for a stop that does not exist, and "
     "one invented corridor claim."),
]

st.set_page_config(page_title="Smart City Delivery Control Tower", layout="wide")
st.title("Smart City Delivery Control Tower: semester results")
st.caption(STAMP)

for title, path, meaning in SECTIONS:
    st.header(title)
    st.info(meaning)
    body = dispatcher_section() if path == REQUESTS else read(path)
    st.markdown(body)

st.divider()
st.caption("Not done: Task 1 weight tuning and the evaluation-function features (the evaluation is not implemented "
           "for the semester rival). The rival is a blocker at search depth 6, ASSUMED from the OEL instance; the "
           "semester instance file names no rival type or depth.")
st.caption(STAMP)
