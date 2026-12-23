"""Data for the semester UI (Task 4 part 5). Loads the city, the parcels, the daily schedule, the risk values and the
rival's context once, and caches them. Nothing here changes an experiment or a result file.

Schedule: the daily CSP's largest feasible subset (semester/csp/daily.py), checked by the independent checker.
Risk: the exact P(delay) per slot from the counted network (semester/risk/exact.py via riskcost.py).
"""
from __future__ import annotations

import json
import time

import numpy as np

from oel.config import load_config
from oel.game.state import GameContext
from semester import api
from semester.csp.checker import check_schedule
from semester.csp.daily import build_cost_table, largest_subset, standalone_costs
from semester.csp.model import PARCELS_PATH, SLOT_LENGTH, Problem, load_daily
from semester.risk.exact import default_model
from semester.risk.riskcost import p_delay_for_slot, risk_lambda, slot_conditions


def load_world():
    """The OEL city, the parcels, the schedule, the checks, the risk per slot and the rival's context.

    Slow the first time (about a minute: the drive-cost table and the schedule), then cached by the UI.
    """
    t0 = time.perf_counter()
    cfg = load_config()
    depot = tuple(cfg.start)
    daily = load_daily()
    parcels = json.loads(PARCELS_PATH.read_text(encoding="utf-8"))["parcel_list"]
    cost, calls, _ = build_cost_table(parcels, api.cost, depot)
    standalone = standalone_costs(parcels, cost, depot)
    schedule, reasons, solves = largest_subset(parcels, daily, cost, depot, standalone)
    pids = sorted(schedule)
    sub = [parcels[p] for p in pids]
    sub_sched = {pos: schedule[p] for pos, p in enumerate(pids)}
    checks = check_schedule(sub_sched, sub, daily["capabilities"], daily["capacity"], daily["bays"], cost,
                            SLOT_LENGTH, depot=depot, horizon=daily["horizon"])
    prob = Problem(parcels, daily["capabilities"], daily["capacity"], daily["bays"], daily["horizon"], cost,
                   SLOT_LENGTH, depot=depot)
    routes = {}
    for v in range(len(daily["capabilities"])):
        seq = [p for _, p in sorted((s, p) for p, (vv, s) in schedule.items() if vv == v)]
        routes[v] = seq
    model = default_model()
    pdelay = {s: p_delay_for_slot(model, s) for s in range(daily["horizon"])}
    lam = risk_lambda()
    ctx = GameContext.for_problem(api._problem(depot, [depot]))
    return {
        "cfg": cfg, "depot": depot, "daily": daily, "parcels": parcels, "schedule": schedule,
        "reasons": reasons, "checks": checks, "prob": prob, "routes": routes, "pdelay": pdelay,
        "lambda": lam, "ctx": ctx, "solves": solves, "cost_calls": calls,
        "seconds": time.perf_counter() - t0,
    }


def slot_label(slot):
    """The rain and rush-hour assumption for a slot, as text for the UI."""
    rain, rush = slot_conditions(slot)
    parts = []
    if rain:
        parts.append("rain")
    if rush:
        parts.append("rush hour")
    return ", ".join(parts) if parts else "normal"


def grid_codes(cfg):
    """The terrain grid as numbers: -1 blocked, 0 road, 1 grass, 2 mud, 3 ford."""
    return np.asarray(cfg.grid)
