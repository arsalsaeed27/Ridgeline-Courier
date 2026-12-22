"""Stamped day-1 results table for the report (semester report part 4). Runs day 1 for C0, C1 and C2.

Run:  venv\\Scripts\\python.exe -m semester.sim.day1_table
Writes semester/report/tables/day1_results.md (stamped).
"""
from pathlib import Path

from oel.stamp import stamp
from semester.sim.day import CONFIGS, Env, run_day

OUT = Path(__file__).resolve().parents[2] / "semester" / "report" / "tables" / "day1_results.md"


def main():
    env = Env()
    rows = []
    for c in CONFIGS:
        r = run_day(c, 1, env)
        ok = r["on_time"] + r["late"] + r["unserved"] == 43
        rows.append((c, r["on_time"], r["late"], r["unserved"], round(r["route_cost"], 1),
                     r["interceptions"], r["reschedule_fail"], "PASS" if ok else "FAIL"))
    lines = [stamp(), "", "Day 1 (seed of day 1, shared by C0, C1 and C2), frozen model and frozen rival. "
             "Plain route cost is the plain terrain map. Consistency: on time + late + unserved = 43.", "",
             "| config | on time | late | unserved | plain route cost | interceptions | reschedule failures | consistency |",
             "|---|---|---|---|---|---|---|---|"]
    lines += [f"| {c} | {a} | {b} | {d} | {e} | {f} | {g} | {h} |" for c, a, b, d, e, f, g, h in rows]
    lines += ["", stamp(), ""]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))
    print("saved:", OUT)


if __name__ == "__main__":
    main()
