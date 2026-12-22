"""Reason table for the C1 scheduled parcels on day 1 (semester Task 4, part 1e). Writes c1_reasons.md.

Run:  venv\\Scripts\\python.exe -m semester.sim.c1_reasons
"""
from pathlib import Path

from oel.stamp import stamp
from semester.sim.day import Env, run_day

OUT = Path(__file__).resolve().parents[2] / "semester" / "report" / "tables" / "c1_reasons.md"


def main():
    env = Env()
    res = run_day("C1", 1, env)
    sched, why, delivered = res["sched"], res["why"], res["delivered"]
    lines = [stamp(), "", "C1, day 1 after the reschedule and planner-cost changes (part 1e). "
             "Reasons are recorded at the point each parcel was lost.", "",
             "## Per scheduled parcel", "",
             "| parcel | vehicle | scheduled slot | window | delivered slot | status | reason |",
             "|---|---|---|---|---|---|---|"]
    counts = {}
    for pid in sorted(sched):
        v, s = sched[pid]
        a, b = env.parcels[pid]["window"]
        dl = delivered.get(pid)
        if dl is None:
            status, reason = "not delivered", why.get(pid, "other")
        elif dl > b:
            status, reason = "delivered late", "delivered after window end"
        else:
            status, reason = "on time", "-"
        counts[reason] = counts.get(reason, 0) + 1
        lines.append(f"| {pid} | {v} | {s} | [{a}, {b}] | {dl if dl is not None else 'not delivered'} | {status} | {reason} |")
    lines += ["", f"## Reason counts ({len(sched)} scheduled parcels)", "", "| reason | parcels |", "|---|---|"]
    lines += [f"| {r} | {n} |" for r, n in sorted(counts.items(), key=lambda kv: -kv[1])]
    lines += ["", f"C1 totals: on time {res['on_time']}, late {res['late']}, unserved {res['unserved']} (of 43).", "", stamp(), ""]
    text = "\n".join(lines)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(text, encoding="utf-8")
    print(text)
    print("saved:", OUT)


if __name__ == "__main__":
    main()
