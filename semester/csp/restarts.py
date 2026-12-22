"""Min-conflicts with seeded restarts on the 64-parcel scale-up (semester Task 2, part 5).

Each restart is one call to minconflicts.solve with a new seed and a chunk of steps. The run stops at
the first of: a schedule with 0 conflicts, RESTART_TOTAL_STEPS steps in total, or WALL_CAP_S seconds.
Nothing is claimed about infeasibility: if no schedule is found in budget, the output says so.

Run:  venv\\Scripts\\python.exe -m semester.csp.restarts
"""
from __future__ import annotations

import json
import time
from pathlib import Path

from oel.config import load_config
from oel.stamp import stamp
from semester import api
from semester.csp.checker import all_passed, check_schedule
from semester.csp.daily import build_cost_table
from semester.csp.minconflicts import solve as minconflicts
from semester.csp.model import SLOT_LENGTH, Problem, load_daily

ROOT = Path(__file__).resolve().parents[2]
SCALEUP_PATH = ROOT / "semester" / "data" / "parcels_scaleup64_38bfda97.json"
TABLE_PATH = ROOT / "semester" / "report" / "tables" / "csp_timing.md"
SCALEUP_HEADING = "## Labelled scale-up: 64 parcels (our experiment, not part of the instructor's instance)"

RESTART_TOTAL_STEPS = 200_000     # total step budget across all restarts
CHUNK_STEPS = 5_000               # steps per restart
WALL_CAP_S = 120.0                # wall-time cap for the whole run
DEPOT = tuple(load_config().start)
BASE_SEED = 2026                  # restart k uses seed BASE_SEED + k


def main():
    """Run the restarts, report the result, check any schedule found, and append the row."""
    daily = load_daily()
    parcels = json.loads(SCALEUP_PATH.read_text(encoding="utf-8"))["parcel_list"]
    print(stamp())
    cost, calls, table_s = build_cost_table(parcels, api.cost, DEPOT)
    prob = Problem(parcels, daily["capabilities"], daily["capacity"], daily["bays"],
                   daily["horizon"], cost, SLOT_LENGTH, depot=DEPOT)
    print(f"OEL cost table: {calls} calls in {table_s:.1f} s (not in the search time)")

    start = time.perf_counter()
    total_steps, restarts, best, schedule = 0, 0, None, None
    while total_steps < RESTART_TOTAL_STEPS and time.perf_counter() - start < WALL_CAP_S:
        restarts += 1
        found, stats = minconflicts(prob, seed=BASE_SEED + restarts, max_steps=CHUNK_STEPS)
        total_steps += stats["steps"]
        best = stats["final_conflicts"] if best is None else min(best, stats["final_conflicts"])
        if stats["solved"]:
            schedule = found
            break
    runtime = time.perf_counter() - start

    if schedule is not None:
        outcome = "schedule found"
        verdict = "found with 0 conflicts"
    elif total_steps >= RESTART_TOTAL_STEPS:
        outcome = "no schedule found within budget (step budget used)"
        verdict = "no schedule found within budget"
    else:
        outcome = "no schedule found within budget (wall-time cap reached)"
        verdict = "no schedule found within budget"
    print(f"restarts: {restarts}, total steps: {total_steps}, best conflicts: {best}, "
          f"runtime: {runtime:.1f} s")
    print(f"outcome: {outcome}")

    checker_lines = []
    if schedule is not None:
        results = check_schedule(schedule, parcels, daily["capabilities"], daily["capacity"],
                                 daily["bays"], cost, SLOT_LENGTH, depot=DEPOT, horizon=daily["horizon"])
        print("checker:")
        for name, passed, detail in results:
            print(f"  {name:<16} {'PASS' if passed else 'FAIL'}  {detail}")
        print("all constraints passed:", all_passed(results))
        checker_lines = [f"checker: {'all PASS' if all_passed(results) else 'FAIL'}"]

    row = (f"| min-conflicts with restarts (chunks of {CHUNK_STEPS}, seeds {BASE_SEED}+k, "
           f"step budget {RESTART_TOTAL_STEPS}, wall cap {int(WALL_CAP_S)} s) | "
           f"{'yes' if schedule is not None else 'no'} | {total_steps} steps in {restarts} restarts; "
           f"{verdict} | - | {best} (best) | {runtime:.1f} |")
    print("\nrow:", row)

    # append the row inside the scale-up section, after the existing min-conflicts row;
    # every other line (including the 130-parcel section) is kept as it is
    text = TABLE_PATH.read_text(encoding="utf-8")
    head, section = text.split(SCALEUP_HEADING)
    lines = section.split("\n")
    idx = max(i for i, line in enumerate(lines) if line.startswith("| min-conflicts |"))
    lines.insert(idx + 1, row)
    if checker_lines:
        lines.insert(len(lines) - 2, "")
        lines.insert(len(lines) - 2, checker_lines[0])
    TABLE_PATH.write_text(head + SCALEUP_HEADING + "\n".join(lines), encoding="utf-8")
    print("updated:", TABLE_PATH)


if __name__ == "__main__":
    main()
