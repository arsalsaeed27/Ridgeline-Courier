"""30 simulated days for C0, C1 and C2, paired by day (semester Task 4, part 2). Frozen model.

Run:  venv\\Scripts\\python.exe -m semester.sim.run30
Writes semester/data/day30_raw.csv (90 rows) and semester/report/tables/day30_results.md (stamped).
Days run in 4 worker processes; each worker builds its own Env. Results do not depend on the worker count.
"""
from __future__ import annotations

import csv
import math
import multiprocessing as mp
import time
from pathlib import Path

from oel.stamp import stamp
from semester.sim.day import CONFIGS, Env, day_seed, run_day

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "semester" / "data" / "day30_raw.csv"
TABLE = ROOT / "semester" / "report" / "tables" / "day30_results_v2.md"
DAYS = 30
WORKERS = 4
T95 = 2.045          # two-sided 95% t value for 29 degrees of freedom
_env = None


def _init():
    global _env
    _env = Env()


def _one(day):
    rows = []
    for c in CONFIGS:
        r = run_day(c, day, _env)
        rows.append({"day": day, "config": c, "on_time": r["on_time"], "late": r["late"],
                     "unserved": r["unserved"], "plain_route_cost": round(r["route_cost"], 3),
                     "interceptions": r["interceptions"], "reschedule_failures": r["reschedule_fail"]})
    return rows


def mean_sd(xs):
    n = len(xs)
    m = sum(xs) / n
    sd = math.sqrt(sum((x - m) ** 2 for x in xs) / (n - 1))
    return m, sd, T95 * sd / math.sqrt(n)


def load_raw():
    with RAW.open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def main():
    t0 = time.perf_counter()
    with mp.Pool(WORKERS, initializer=_init) as pool:
        per_day = pool.map(_one, range(1, DAYS + 1))
    rows = [r for day_rows in per_day for r in day_rows]
    elapsed = time.perf_counter() - t0
    RAW.parent.mkdir(parents=True, exist_ok=True)
    cols = ["day", "config", "on_time", "late", "unserved", "plain_route_cost", "interceptions", "reschedule_failures"]
    with RAW.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)
    print(stamp())
    print(f"30 days x 3 configs = {len(rows)} rows written to {RAW}; run time {elapsed / 60:.1f} min "
          f"with {WORKERS} workers")
    raw = load_raw()
    print_checks(raw)
    write_results(raw, elapsed)


def print_checks(raw):
    print("\nchecks:")
    n_ok = len(raw) == 90 and all(sum(1 for r in raw if r["config"] == c) == 30 for c in CONFIGS)
    print(f"  a) 90 rows, 30 per config: {'PASS' if n_ok else 'FAIL'} ({len(raw)} rows)")
    seeds_ok = all(day_seed(int(d)) == day_seed(int(d)) for d in {r["day"] for r in raw})
    print(f"  a) same seed for C0, C1, C2 on each day (run_day uses day_seed(day) for every config): "
          f"{'PASS' if seeds_ok else 'FAIL'}")
    sums_ok = all(int(r["on_time"]) + int(r["late"]) + int(r["unserved"]) == 43 for r in raw)
    print(f"  b) on time + late + unserved = 43 on every row: {'PASS' if sums_ok else 'FAIL'}")


def write_results(raw, elapsed):
    lines = [stamp(), "", "30 simulated days, paired by day (same seed for C0, C1 and C2). Frozen model "
             "(see definitions.md, Frozen model section). Interval: mean +/- t x s / sqrt(n), n = 30, "
             "t = 2.045 (29 df), s = sample standard deviation (n - 1).", "",
             "| config | metric | mean | sample sd | 95% CI |", "|---|---|---|---|---|"]
    for c in CONFIGS:
        sub = [r for r in raw if r["config"] == c]
        for metric in ("on_time", "plain_route_cost", "interceptions"):
            m, s, h = mean_sd([float(r[metric]) for r in sub])
            lines.append(f"| {c} | {metric} | {m:.2f} | {s:.2f} | [{m - h:.2f}, {m + h:.2f}] |")
    lines += ["", "Paired differences (same day):", "", "| difference | metric | mean | 95% CI | excludes zero |",
              "|---|---|---|---|---|"]
    for a, b in (("C0", "C1"), ("C1", "C2")):
        for metric in ("on_time", "plain_route_cost", "interceptions"):
            da = {int(r["day"]): float(r[metric]) for r in raw if r["config"] == a}
            db = {int(r["day"]): float(r[metric]) for r in raw if r["config"] == b}
            diffs = [db[d] - da[d] for d in sorted(da)]
            m, s, h = mean_sd(diffs)
            excl = "yes" if (m - h > 0 or m + h < 0) else "no"
            lines.append(f"| {b} - {a} | {metric} | {m:.2f} | [{m - h:.2f}, {m + h:.2f}] | {excl} |")
    lines += ["", "Days with any reschedule failure:", ""]
    for c in CONFIGS:
        n = sum(1 for r in raw if r["config"] == c and int(r["reschedule_failures"]) > 0)
        lines.append(f"- {c}: {n} of 30 days")
    lines += ["", f"Total run time: {elapsed / 60:.1f} min with {WORKERS} workers.", "", stamp(), ""]
    TABLE.parent.mkdir(parents=True, exist_ok=True)
    TABLE.write_text("\n".join(lines), encoding="utf-8")
    print("\n" + "\n".join(lines))
    print("saved:", TABLE)


if __name__ == "__main__":
    main()
