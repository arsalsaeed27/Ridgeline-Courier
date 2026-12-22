"""Per-vehicle time breakdown, window and horizon diagnosis for day 1 (semester Task 4, part 1f).

Run:  venv\\Scripts\\python.exe -m semester.sim.horizon_breakdown
Writes semester/report/tables/horizon_breakdown.md (stamped).
"""
from pathlib import Path

from oel.stamp import stamp
from semester.csp.model import Problem, SLOT_LENGTH
from semester.sim.day import HORIZON, Env, run_day

OUT = Path(__file__).resolve().parents[2] / "semester" / "report" / "tables" / "horizon_breakdown.md"


def main():
    env = Env()
    caps = env.daily["capabilities"]
    results = {c: run_day(c, 1, env) for c in ("C0", "C1", "C2")}
    r1 = results["C1"]
    sched = r1["sched"]
    prob = Problem(env.parcels, caps, env.daily["capacity"], env.daily["bays"], env.daily["horizon"],
                   env.cost_csp, SLOT_LENGTH, depot=env.depot)
    lines = [stamp(), "", "Day 1 (same seed). Planned = CSP route time (planner costs, the CSP's model). "
             "Driving = nominal planner step costs; slip overhead = extra cost on slipped moves; "
             "waiting = time held at a pickup until its slot starts. Blocked waits are 1 unit each.", ""]
    for c in ("C1", "C2"):
        r = results[c]
        lines += [f"## {c}: per vehicle", "",
                  "| vehicle | parcels | planned route time | driving | waiting | slip overhead | blocked waits | "
                  "clock at end | planned minus (driving + waiting + slips) |",
                  "|---|---|---|---|---|---|---|---|---|"]
        print(f"\n{c}: per vehicle")
        for v in range(len(caps)):
            seq = [pid for _, pid in sorted((s, pid) for pid, (vv, s) in sched.items() if vv == v)]
            planned = prob.route_time(seq) if seq else 0.0
            drive, wait, slip = r["drive"][v], r["wait"][v], r["slipx"][v]
            clock = r["end"][v]["clock"]
            diff = planned - (drive + wait + slip)
            row = (f"| {v} | {len(seq)} | {planned:.0f} | {drive:.0f} | {wait:.0f} | {slip:.0f} | "
                   f"{'-' if c != 'C1' else ''}{clock - (drive + wait + slip):.0f} | {clock:.0f} | {diff:.0f} |")
            lines.append(row)
            print(row)
        lines.append("")
    # window-closed and horizon-end parcels, from C1
    print("\nwindow closed before the reschedule (C1):")
    lines += ["## Parcels whose window had closed before the reschedule (C1)", "",
              "| parcel | window | vehicle | scheduled slot | picked up in slot | dropped in slot | reschedule slot |",
              "|---|---|---|---|---|---|---|"]
    for pid, why in sorted(r1["why"].items()):
        if "window closed" in why:
            v, s = sched[pid]
            a, b = env.parcels[pid]["window"]
            pk = r1["picked"].get(pid)
            row = (f"| {pid} | [{a}, {b}] | {v} | {s} | {pk[1] if pk else 'never'} | "
                   f"{r1['delivered'].get(pid, 'never')} | {r1['resched_t'][0] if r1['resched_t'] else '-'} |")
            lines.append(row)
            print(row)
    print("\nhorizon end (C1):")
    lines += ["", "## Parcels lost at the horizon (C1)", "",
              "| parcel | vehicle | vehicle clock at end | cells left on its current planned leg | queued legs left |",
              "|---|---|---|---|---|"]
    for pid, why in sorted(r1["why"].items()):
        if why.startswith("horizon end"):
            v, _ = sched[pid]
            e = r1["end"][v]
            row = f"| {pid} | {v} | {e['clock']:.0f} | {e['path_left']} | {e['legs_left']} |"
            lines.append(row)
            print(row)
    lines += ["", f"Reschedule times (slot of the earliest active vehicle): {r1['resched_t']}; "
              f"events fired at (slot, vehicle clock): {r1['fire_clock']}", ""]
    print("\nreschedule slots:", r1["resched_t"], " fire clocks:", r1["fire_clock"])
    lines += ["## Four-column results, plain route cost (day 1)", "",
              "| config | on time | late | unserved | plain route cost | consistency (on time + late + unserved = 43) |",
              "|---|---|---|---|---|---|"]
    print("\nfour-column results:")
    for c in ("C0", "C1", "C2"):
        r = results[c]
        ok = "PASS" if r["on_time"] + r["late"] + r["unserved"] == 43 else "FAIL"
        row = f"| {c} | {r['on_time']} | {r['late']} | {r['unserved']} | {r['route_cost']:.1f} | {ok} |"
        lines.append(row)
        print(row)
    lines += ["", stamp(), ""]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(lines), encoding="utf-8")
    print("saved:", OUT)


if __name__ == "__main__":
    main()
