"""Convert the stamped result tables (Markdown) into LaTeX table files, so no number is typed by hand.

Input: the stamped .md files listed in SOURCES and the two tables in semester/dispatcher/requests.md.
Output: semester/report/tables/tex/<name>.tex, one file per source, each table in a resizebox with a caption,
a label and the stamp line kept under it.

Run:  venv\\Scripts\\python.exe -m semester.report.md2tex
"""
from __future__ import annotations

import re
from pathlib import Path

from oel.stamp import stamp

ROOT = Path(__file__).resolve().parents[2]
TABLES = ROOT / "semester" / "report" / "tables"
OUT = TABLES / "tex"
REQUESTS = ROOT / "semester" / "dispatcher" / "requests.md"
SOURCES = ["day30_results_v2", "rival_games_v2", "csp_timing", "bn_tables", "bn_inference",
           "horizon_bound", "c1_reasons", "day1_results"]
UNICODE = {"×": r"$\times$", "–": "--", "—": "---", "≈": r"$\approx$", "≤": r"$\leq$", "≥": r"$\geq$",
           "−": "-", "‑": "-", "’": "'", "‘": "'", "“": '"', "”": '"', "→": r"$\rightarrow$", "…": "..."}


def esc(text: str) -> str:
    """LaTeX-escape one cell or sentence; **bold** and `code` become \\textbf and \\texttt."""
    for ch, rep in UNICODE.items():
        text = text.replace(ch, rep)
    parts = re.split(r"(\*\*[^*]+\*\*|`[^`]+`)", text)
    out = []
    for part in parts:
        if part.startswith("**") and part.endswith("**"):
            out.append(r"\textbf{" + _plain(part[2:-2]) + "}")
        elif part.startswith("`") and part.endswith("`"):
            out.append(r"\texttt{" + _plain(part[1:-1]) + "}")
        else:
            out.append(_plain(part))
    return "".join(out)


def _plain(text: str) -> str:
    repl = {"\\": r"\textbackslash{}", "&": r"\&", "%": r"\%", "$": r"\$", "#": r"\#", "_": r"\_",
            "{": r"\{", "}": r"\}", "~": r"\textasciitilde{}", "^": r"\textasciicircum{}"}
    return "".join(repl.get(c, c) for c in text)


def parse(md_text: str):
    """Yield ('table', caption, header, rows) and ('text', line) blocks in order."""
    lines = md_text.splitlines()
    caption = ""
    i = 0
    while i < len(lines):
        line = lines[i].rstrip()
        if line.startswith("#"):
            caption = line.lstrip("#").strip()
            i += 1
            continue
        if line.startswith("|"):
            block = []
            while i < len(lines) and lines[i].startswith("|"):
                block.append(lines[i].strip())
                i += 1
            cells = [[c.strip() for c in row.strip("|").split("|")] for row in block
                     if not re.match(r"^\|?\s*:?-+", row)]
            if cells:
                yield ("table", caption, cells[0], cells[1:])
            continue
        if line.strip():
            yield ("text", line.strip())
        i += 1


def table_tex(name, index, caption, header, rows, raw_caption=False):
    """One LaTeX table, sized to the column width. A raw caption is already LaTeX (used for file names)."""
    ncols = len(header)
    spec = "l" * ncols
    body = [" & ".join(esc(c) for c in header) + r" \\ \hline"]
    body += [" & ".join(esc(c) for c in row) + r" \\" for row in rows if len(row) == ncols]
    label = f"tab:{name}-{index}"
    return "\n".join([
        r"\begin{table}[t]",
        r"\centering",
        r"\caption{" + (caption if raw_caption else esc(caption or name)) + r"}",
        r"\label{" + label + "}",
        r"\resizebox{\columnwidth}{!}{%",
        r"\begin{tabular}{" + spec + "}",
        r"\hline",
        *body,
        r"\hline",
        r"\end{tabular}}",
        r"\end{table}",
        ""])


def convert_md(name):
    """Convert one stamped Markdown result file to its .tex table file."""
    text = (TABLES / f"{name}.md").read_text(encoding="utf-8")
    out, index = [], 0
    for block in parse(text):
        if block[0] == "table":
            index += 1
            cap = block[1] if block[1] and block[1] != name else r"\texttt{" + name.replace("_", r"\_") + "}"
            out.append(table_tex(name, index, cap, block[2], block[3], raw_caption=cap.startswith("\\texttt")))
        else:
            out.append(r"{\footnotesize " + esc(block[1]) + r"}\par")
            out.append("")
    return "\n".join(out)


def requests_tables():
    """The dispatcher table with both expectation columns: original (from the request list) and revised
    (the revised expectations are not decided yet, so they are marked as TODO)."""
    text = REQUESTS.read_text(encoding="utf-8")
    original, results = {}, {}
    for block in parse(text):
        if block[0] != "table":
            continue
        _, caption, header, rows = block
        if header and header[0] == "id" and "expected tool calls" in header:
            for row in rows:
                original[row[0]] = row[2]
        if header and header[0] == "id" and "result" in header:
            for row in rows:
                results[row[0]] = row
    rows = []
    for rid, row in results.items():
        tools_called, expected, steps, result = row[1], original.get(rid, row[2]), row[3], row[4]
        if rid == "R9":
            revised = "see R9b (stop 5 does not exist)"
        elif rid in ("R3", "R6", "R10"):
            revised = "plan route"
        else:
            revised = expected
        rows.append([rid, tools_called, expected, revised, steps, result])
    header = ["id", "tools called", "original expected", "revised expected", "steps", "result"]
    return table_tex("requests", 1, "Dispatcher requests: tools called, original and revised expectations, result",
                     header, rows) + "\n" + "{\\footnotesize " + esc(stamp()) + "}\\par\n"


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for name in SOURCES:
        tex = convert_md(name)
        (OUT / f"{name}.tex").write_text(tex, encoding="utf-8")
        print("wrote", OUT / f"{name}.tex", f"({tex.count(r'\\begin{table}')} tables)")
    (OUT / "requests.tex").write_text(requests_tables(), encoding="utf-8")
    print("wrote", OUT / "requests.tex")


if __name__ == "__main__":
    main()
