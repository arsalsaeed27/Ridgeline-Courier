"""Every number quoted in a report section must be found in a result output (or a config value).

Two levels, reported separately:
  STRICT  the claims in oel/experiments/key_numbers.py: recomputed from a named source and checked
          to be quoted in its section. These FAIL the check when they are wrong.
  LOOSE   every other numeric token in report/sections/*.md: it must equal (within the rounding
          of the quoted text) some number in results/tables or in the instance configuration. A
          match proves only that the number occurs in an output, not that the sentence is right,
          so it is a coverage check. Unmatched tokens are listed for review.

    python -m oel.experiments.quote_check
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import pandas as pd

from oel.config import load_config
from oel.stamp import RESULTS_DIR, get_logger, save_table, stamp

SECTIONS = Path(__file__).resolve().parents[2] / "report" / "sections"
NUMBER = re.compile(r"(?<![\w.])(\d{1,3}(?:,\d{3})+|\d+)(\.\d+)?")
SKIP_LINE = re.compile(r"^_.*\|.*_$|instance 38bfda97|^\s*\|[\s:|-]+\|\s*$")     # stamp lines, table rules
IGNORE = {"38bfda97", "505099", "506676", "534732", "534733"}                      # CMS / instance ids
SECTION_TITLE = re.compile(r"^#+ ")
# numbers that come from outside our outputs, each with its reason (kept visible here on purpose)
EXTERNAL = {2400.0: "provider's per-request token need, from the HTTP 413 messages of the Groq tier"}
PLAN_ID = re.compile(r"\b[0-9a-f]{12}\b")


def _tokens(text: str):
    """(value, decimals, token) for each number in a line (commas removed)."""
    for m in NUMBER.finditer(text):
        whole = m.group(1)
        if whole in IGNORE:
            continue
        frac = m.group(2) or ""
        value = float((whole.replace(",", "")) + frac)
        yield value, len(frac) - 1 if frac else 0, m.group(0)


def source_values() -> list:
    """Every number in results/tables (csv, md, json) and in the instance configuration."""
    values = []
    for path in (RESULTS_DIR / "tables").glob("*"):
        if path.name.startswith(("quote_check", "key_numbers")):    # the checks' own outputs: not sources
            continue
        if path.suffix in (".csv", ".md", ".json"):
            text = path.read_text(encoding="utf-8", errors="ignore")
            values += [float(x.replace(",", "")) for x in re.findall(r"-?\d[\d,]*\.?\d*", text)
                       if x.replace(",", "").replace(".", "", 1).lstrip("-").isdigit()]
    cfg = load_config()
    values += [float(cfg.slip), float(cfg.fuel_reserve), float(cfg.fuel_capacity), float(cfg.max_steps),
               float(cfg.rival_depth), float(cfg.agent_depth), float(cfg.up_cost), float(cfg.up_fuel),
               float(cfg.regen), float(cfg.failed_move_cost), float(cfg.n)]
    values += [float(x) for x in ([cfg.start[0], cfg.start[1]] + [c for s in cfg.stops for c in s])]
    # seed offsets written in the code (seed = BASE_SEED + offset + i): constants, not results
    values += [1000.0, 5000.0, 7000.0, 2000.0]
    # external figures quoted with their source (see EXTERNAL)
    values += list(EXTERNAL)
    # every number a STRICT claim recomputes (each of those is checked against its own source)
    from oel.experiments import key_numbers
    for claim in key_numbers.claims():
        values += [float(x.replace(",", "")) for x in re.findall(r"-?\d[\d,]*\.?\d*", claim[3])
                   if x.replace(",", "").replace(".", "", 1).isdigit()]
    return values


def inventory() -> pd.DataFrame:
    values = source_values()
    rows = []
    files = sorted(SECTIONS.glob("*.md")) + [SECTIONS.parent / "ieee.tex"]
    for path in files:
        text = path.read_text(encoding="utf-8")
        if path.suffix == ".tex":                  # only the body: the preamble has class options, not results
            text = text[text.index("\\begin{document}"):text.index("\\end{document}")]
            text = text.replace("$\\times$", "×").replace("$", "").replace("\\", "")
        in_code = False
        for n, line in enumerate(text.splitlines(), 1):
            if line.strip().startswith("```"):
                in_code = not in_code
                continue
            if in_code or SKIP_LINE.search(line) or SECTION_TITLE.match(line):
                continue
            line = PLAN_ID.sub(" ", line)              # plan ids (12-digit hashes) are identifiers, not numbers
            for value, decimals, token in _tokens(line):
                tol = 0.5 * 10 ** (-decimals) + 1e-9
                hit = any(abs(v - value) <= tol for v in values)
                rows.append({"section": path.name, "line": n, "quoted": token, "matched_in_output": hit})
    return pd.DataFrame(rows, columns=["section", "line", "quoted", "matched_in_output"])


def summary(table: pd.DataFrame) -> pd.DataFrame:
    g = table.groupby("section").agg(numbers=("quoted", "size"), matched=("matched_in_output", "sum"))
    g["unmatched"] = g.numbers - g.matched
    return g.reset_index()


def main() -> int:
    log = get_logger("quote_check")
    table = inventory()
    per_section = summary(table)
    save_table(table, "quote_check")
    save_table(per_section, "quote_check_summary")
    log.info("loose check (every number in report/sections):\n%s", per_section.to_string(index=False))
    log.info("%d of %d quoted numbers appear in a result or config value", int(table.matched_in_output.sum()),
             len(table))
    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main())
