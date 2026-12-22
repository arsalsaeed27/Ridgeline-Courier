"""The semester dispatcher's four tools (Task 4 part 3). Nothing else is exposed to the LLM.

  plan_route(start, goal)   OEL planner route (semester/api.py, fuel reserve 0). Returns a route_id.
  simulate(route)           planned cost and cell count of a route returned by plan_route (route = route_id).
  reschedule(pool)          the CSP's largest-subset reschedule (frozen rules) for the given parcel ids.
  query_risk(slot)          P(delay) for a time slot, exact from the risk network (semester/risk/riskcost.py).

Every tool returns a dict with a "summary" line and the group stamp. Errors are returned as {"error": ...}.
"""
from __future__ import annotations

import json
from functools import lru_cache

from oel.stamp import stamp
from semester import api
from semester.risk.riskcost import route_cells

ROUTES = {}          # route_id -> {"start", "goal", "cells", "cost"} for this request
_EXACT = {}


def _cells(value):
    """[row, col] from the model's JSON -> tuple; raises ValueError on a bad cell."""
    if not (isinstance(value, (list, tuple)) and len(value) == 2):
        raise ValueError(f"a cell must be [row, col], got {value!r}")
    return (int(value[0]), int(value[1]))


def plan_route(start, goal):
    """Plan an OEL route from start to goal. Returns route_id, cell count and planned cost."""
    try:
        a, b = _cells(start), _cells(goal)
    except (ValueError, TypeError) as err:
        return {"error": str(err), "stamp": stamp()}
    res = api.plan(a, [b])
    if not res.solved:
        return {"error": f"no route from {list(a)} to {list(b)}", "stamp": stamp()}
    route_id = f"R{len(ROUTES) + 1}"
    cells = route_cells(res)
    ROUTES[route_id] = {"start": a, "goal": b, "cells": cells, "cost": float(res.cost)}
    return {"route_id": route_id, "cells": len(cells), "planned_cost": round(float(res.cost), 2),
            "summary": f"{route_id}: {len(cells)} cells, planned cost {res.cost:.1f}", "stamp": stamp()}


def simulate(route):
    """Planned cost and cell count of a route_id from plan_route."""
    entry = ROUTES.get(str(route))
    if entry is None:
        return {"error": f"unknown route {route!r}; call plan_route first", "stamp": stamp()}
    return {"route_id": route, "cells": len(entry["cells"]), "planned_cost": round(entry["cost"], 2),
            "summary": f"{route}: {len(entry['cells'])} cells, planned cost {entry['cost']:.1f}", "stamp": stamp()}


@lru_cache(maxsize=1)
def _daily_costs():
    """The CSP's drive-cost table for the daily parcels (built once per process)."""
    from oel.config import load_config
    from semester.csp.daily import build_cost_table
    from semester.csp.model import load_daily
    daily = load_daily()
    depot = tuple(load_config().start)
    cost, _, _ = build_cost_table(daily["parcels"], api.cost, depot)
    return daily, depot, cost


def reschedule(pool):
    """Reschedule the given parcel ids with the CSP's largest-subset rule (the frozen rules, all vehicles)."""
    from semester.csp.daily import largest_subset, standalone_costs
    try:
        ids = sorted({int(p) for p in pool})
    except (TypeError, ValueError):
        return {"error": f"pool must be a list of parcel ids, got {pool!r}", "stamp": stamp()}
    daily, depot, cost = _daily_costs()
    n = len(daily["parcels"])
    if not ids or any(p < 0 or p >= n for p in ids):
        return {"error": f"parcel ids must be between 0 and {n - 1}", "stamp": stamp()}
    sub = [daily["parcels"][p] for p in ids]
    standalone = standalone_costs(sub, cost, depot)
    schedule, left, _ = largest_subset(sub, daily, cost, None, standalone)
    placed = {ids[i]: {"vehicle": int(v), "slot": int(s)} for i, (v, s) in schedule.items()}
    dropped = {ids[i]: why for i, why in left.items()}
    return {"placed": placed, "dropped": dropped,
            "summary": f"placed {len(placed)} of {len(ids)} parcels; dropped {len(dropped)}", "stamp": stamp()}


def query_risk(slot):
    """P(delay) for a time slot (exact, from the counted risk network) and the road factor 1 + lambda P."""
    from semester.risk.exact import default_model
    from semester.risk.riskcost import p_delay_for_slot, risk_lambda
    try:
        s = int(slot)
    except (TypeError, ValueError):
        return {"error": f"slot must be an integer, got {slot!r}", "stamp": stamp()}
    if not 0 <= s < 8:
        return {"error": "slot must be between 0 and 7", "stamp": stamp()}
    if "model" not in _EXACT:
        _EXACT["model"] = default_model()
    p = p_delay_for_slot(_EXACT["model"], s)
    factor = 1.0 + risk_lambda() * p
    return {"slot": s, "p_delay": round(p, 4), "road_factor": round(factor, 4),
            "summary": f"slot {s}: P(delay) {p:.3f}, road factor {factor:.3f}", "stamp": stamp()}


TOOLS = {"plan_route": plan_route, "simulate": simulate, "reschedule": reschedule, "query_risk": query_risk}


def call(name, arguments):
    """Run one tool by name with JSON arguments. Unknown names and bad arguments return an error dict."""
    if name not in TOOLS:
        return {"error": f"unknown tool {name!r}; the tools are {sorted(TOOLS)}", "stamp": stamp()}
    try:
        kwargs = json.loads(arguments) if isinstance(arguments, str) else dict(arguments or {})
    except json.JSONDecodeError as err:
        return {"error": f"arguments are not valid JSON: {err}", "stamp": stamp()}
    try:
        return TOOLS[name](**kwargs)
    except TypeError as err:
        return {"error": f"bad arguments for {name}: {err}", "stamp": stamp()}
