"""Timing table: backtracking vs min-conflicts on the daily and stress instances (semester Task 2).

Run:  venv\\Scripts\\python.exe -m semester.csp.timing
Writes semester/report/tables/csp_timing.md (stamped) and prints the same table.

Choices, the same as the daily run: slot length 100; depot limit = charging_bays (2); rule (f) as written.
Budgets: backtracking stops after BACKTRACK_TRIES assignments (needed for the infeasible stress instance);
min-conflicts stops after MC_STEPS steps. Min-conflicts uses seed MC_SEED.
"""
from __future__ import annotations

import json
import time
from pathlib import Path

from oel.config import load_config
from oel.stamp import stamp
from semester import api
from semester.csp.backtrack import solve as backtrack
from semester.csp.checker import all_passed, check_schedule
from semester.csp.daily import build_cost_table
from semester.csp.minconflicts import solve as minconflicts
from semester.csp.model import SLOT_LENGTH, Problem, load_daily

ROOT = Path(__file__).resolve().parents[2]
STRESS_PATH = ROOT / "semester" / "data" / "parcels_stress_38bfda97.json"
TABLE_PATH = ROOT / "semester" / "report" / "tables" / "csp_timing.md"

DEPOT = tuple(load_config().start)   # every route starts here (constraint g)
BACKTRACK_TRIES = 2000        # budget for the backtracking search (infeasible stress case)
MC_STEPS = 5000               # step limit for min-conflicts
MC_SEED = 2026                # seed for min-conflicts start and tie-breaks


SCALEUP_PATH = ROOT / "semester" / "data" / "parcels_scaleup64_38bfda97.json"
SCALEUP_HEADING = ("## Labelled scale-up: 64 parcels (our experiment, not part of the instructor's instance)")


def instance(name):
    """Return (parcels, daily instance dict) for 'daily', 'stress' or 'scaleup'."""
    daily = load_daily()
    if name == "daily":
        return daily["parcels"], daily
    path = STRESS_PATH if name == "stress" else SCALEUP_PATH
    return json.loads(path.read_text(encoding="utf-8"))["parcel_list"], daily


def run_instance(name):
    """Solve one instance with both methods, check the solved schedules, and return the rows."""
    parcels, daily = instance(name)
    cost, calls, table_s = build_cost_table(parcels, api.cost, DEPOT)
    prob = Problem(parcels, daily["capabilities"], daily["capacity"], daily["bays"],
                   daily["horizon"], cost, SLOT_LENGTH, depot=DEPOT)
    rows = []

    schedule, bt = backtrack(prob, max_tries=BACKTRACK_TRIES)
    rows.append({"instance": name, "method": "backtracking (MRV + forward checking)",
                 "solved": schedule is not None,
                 "effort": f"{bt['assignments_tried']} assignments tried, {bt['backtracks']} backtracks"
                           + (" (budget reached)" if bt["budget_exceeded"] else ""),
                 "start_conflicts": "-", "final_conflicts": "-",
                 "runtime_s": bt["runtime_s"], "schedule": schedule})

    schedule, mc = minconflicts(prob, seed=MC_SEED, max_steps=MC_STEPS)
    rows.append({"instance": name, "method": "min-conflicts",
                 "solved": mc["solved"],
                 "effort": f"{mc['steps']} steps",
                 "start_conflicts": mc["start_conflicts"], "final_conflicts": mc["final_conflicts"],
                 "runtime_s": mc["runtime_s"], "schedule": schedule})

    for row in rows:
        row["checker"] = None
        if row["schedule"] is not None:
            results = check_schedule(row["schedule"], parcels, daily["capabilities"], daily["capacity"],
                                     daily["bays"], cost, SLOT_LENGTH, depot=DEPOT, horizon=daily["horizon"])
            row["checker"] = results
    return rows, calls, table_s


def main():
    """Run both instances, print and save the stamped table, and print the checker results."""
    stamp_line = stamp()
    all_rows = []
    print(stamp_line)
    print(f"choices: slot length {SLOT_LENGTH}; depot limit = charging_bays = {load_daily()['bays']}; "
          f"rule (f) as written (cannot fail without a fuel model); backtracking budget {BACKTRACK_TRIES} "
          f"(stress only); min-conflicts seed {MC_SEED}, step limit {MC_STEPS}")
    for name in ("daily", "stress"):
        t0 = time.perf_counter()
        rows, calls, table_s = run_instance(name)
        print(f"[{name}] OEL cost table: {calls} calls in {table_s:.1f} s "
              f"(not in the solve runtimes); instance total {time.perf_counter() - t0:.1f} s")
        all_rows.extend(rows)

    lines = [stamp_line, "", "| instance | method | solved | effort | start conflicts | final conflicts | runtime (s) |",
             "|---|---|---|---|---|---|---|"]
    for r in all_rows:
        lines.append(f"| {r['instance']} | {r['method']} | {'yes' if r['solved'] else 'no'} | {r['effort']} | "
                     f"{r['start_conflicts']} | {r['final_conflicts']} | {r['runtime_s']:.3f} |")
    print("\n" + "\n".join(lines))

    print("\nchecker on solved schedules:")
    for r in all_rows:
        if r["checker"] is None:
            print(f"  {r['instance']:<7} {r['method']:<38} not solved, checker not run")
            continue
        verdict = "all PASS" if all_passed(r["checker"]) else "FAIL"
        print(f"  {r['instance']:<7} {r['method']:<38} {verdict}")
        for name, passed, detail in r["checker"]:
            print(f"      {name:<16} {'PASS' if passed else 'FAIL'}  {detail}")

    TABLE_PATH.parent.mkdir(parents=True, exist_ok=True)
    TABLE_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\nsaved:", TABLE_PATH)


def main_scaleup():
    """Run the 64-parcel scale-up and append it as a labelled section (the other sections are not touched).

    A previous scale-up section, if present, is replaced; everything before the heading is kept byte for byte.
    """
    stamp_line = stamp()
    bound = load_daily()
    max_parcels = bound["bays"] * bound["capacity"] * bound["horizon"]
    print(stamp_line)
    print(f"feasibility bound: bays {bound['bays']} x capacity {bound['capacity']} x slots {bound['horizon']} "
          f"= {max_parcels} parcels at most; scale-up has 64, so the bound is met exactly")
    t0 = time.perf_counter()
    rows, calls, table_s = run_instance("scaleup")
    print(f"[scaleup] OEL cost table: {calls} calls in {table_s:.1f} s; total {time.perf_counter() - t0:.1f} s")

    lines = [SCALEUP_HEADING, "", "Seed: h[0:16] of sha256(sorted CMS IDs + '|scaleup64'). "
             f"Feasibility bound: {bound['bays']} vehicles x {bound['capacity']} parcels x {bound['horizon']} slots "
             f"= {max_parcels} parcels, so 64 is the largest size the bound allows.", "",
             "| method | solved | effort | start conflicts | final conflicts | runtime (s) |",
             "|---|---|---|---|---|---|"]
    for r in rows:
        lines.append(f"| {r['method']} | {'yes' if r['solved'] else 'no'} | {r['effort']} | "
                     f"{r['start_conflicts']} | {r['final_conflicts']} | {r['runtime_s']:.3f} |")
    lines += ["", stamp_line]
    print("\n" + "\n".join(lines))

    print("\nchecker on solved scale-up schedules:")
    for r in rows:
        if r["checker"] is None:
            print(f"  {r['method']:<38} not solved, checker not run")
            continue
        print(f"  {r['method']:<38} {'all PASS' if all_passed(r['checker']) else 'FAIL'}")
        for name, passed, detail in r["checker"]:
            print(f"      {name:<16} {'PASS' if passed else 'FAIL'}  {detail}")

    existing = TABLE_PATH.read_text(encoding="utf-8")
    head = existing.split(SCALEUP_HEADING)[0].rstrip("\n") + "\n"
    TABLE_PATH.write_text(head + "\n" + "\n".join(lines) + "\n", encoding="utf-8")
    print("\nappended to:", TABLE_PATH)


if __name__ == "__main__":
    import sys
    main_scaleup() if "--scaleup" in sys.argv else main()
