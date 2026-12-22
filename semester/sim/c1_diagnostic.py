"""DIAGNOSTIC COPY of semester/sim/day.py (adds counters only; the original is unchanged).

One simulated delivery day for C0, C1 and C2 (semester Task 4, part 1). No LLM here.

Definitions (see semester/report/definitions.md):
  * on time: delivered in a slot inside the parcel's own window [start, start + 3]; later is late;
    a parcel not delivered by the end of the day (slot 8) is unserved.
  * interception: the rival enters a cell on the vehicle's remaining planned path (the rest of the
    current leg) before the vehicle passes it; each parcel is counted at most once per day.
  * day: the fixed 43-parcel set; a seed per day for the rival and the slips; disruptions at slots 2, 4, 6.
  * C0: OEL planner routes, parcels in a fixed order (id order), vehicles assigned round-robin among the
    capable ones, no CSP. Disruptions trigger replanning of the remaining routes; a breakdown leaves the
    broken vehicle's queued parcels unserved (no reassignment without a CSP).
  * C1: CSP assigns parcels to vehicles and slots; OEL planner routes each vehicle. Each disruption
    triggers a CSP reschedule of every parcel not yet picked up.
  * C2: C1 with the risk-aware cost in routing (road cost x (1 + lambda P(delay)) per slot, lambda 0.7,
    fuel reserve 0). The CSP drive-time check still uses plain OEL costs.

Simplifications (stated in definitions.md):
  * The rival is a seeded random walk (not the OEL blocker yet); it moves one cell per vehicle move.
  * Slip: with the instance's slip probability a move goes to a random perpendicular neighbour;
    the vehicle then replans its current leg. Route cost is the plain OEL terrain cost of cells entered
    (no hills, no fuel), so it is comparable across configurations.
  * A parcel is picked up no earlier than its window opens (C0) or its scheduled slot (C1, C2).
  * The depot outage blocks departures from the depot in slot 6. Our routes start at the depot only at
    the start of the day, so it has no effect unless a departure falls in slot 6 (the count is reported).

Run:  venv\\Scripts\\python.exe -m semester.sim.day
"""
from __future__ import annotations

import time

import numpy as np

from oel.config import BASE_SEED, load_config
from oel.stamp import stamp
from oel.world.grid import build_cost_map
from semester import api
from semester.csp.backtrack import solve as csp_solve
from semester.csp.daily import build_cost_table
from semester.csp.model import SLOT_LENGTH, Problem, load_daily
from semester.csp.parcels import reachable_cells
from semester.risk.exact import default_model
from semester.risk.riskcost import (p_delay_for_slot, planner_route, risk_lambda, route_cells)

SLOT = SLOT_LENGTH
HORIZON = 8
CONFIGS = ("C0", "C1", "C2")
DISRUPTIONS = [  # from semester/data/semester_38bfda97.json (checked against the user's list)
    {"slot": 2, "type": "vehicle_breakdown", "target": 1},
    {"slot": 4, "type": "rival_swarm", "target": 4},
    {"slot": 6, "type": "depot_outage", "target": 1},
]
DIRS = ((1, 0), (-1, 0), (0, 1), (0, -1))


def day_seed(day):
    """Seed for one simulated day: BASE_SEED + 4000 + day (the OEL uses +2000 for its admissibility check)."""
    return BASE_SEED + 4000 + day


class Env:
    """Map, parcels, cost functions and the caches shared by all days and configurations."""

    def __init__(self):
        cfg = load_config()
        self.cfg = cfg
        self.grid = np.asarray(cfg.grid)
        self.cost_map = build_cost_map(cfg.grid, cfg.terrain_cost)
        self.slip = float(cfg.slip)
        self.depot = tuple(cfg.start)
        self.daily = load_daily()
        import json
        from semester.csp.model import PARCELS_PATH
        self.parcels = json.loads(PARCELS_PATH.read_text(encoding="utf-8"))["parcel_list"]
        self.reachable = reachable_cells(self.grid.tolist(), self.depot)
        self.cost_csp, _, _ = build_cost_table(self.parcels, api.cost, self.depot)
        model = default_model()
        lam = risk_lambda()
        self.factor = {s: 1.0 + lam * p_delay_for_slot(model, s) for s in range(HORIZON)}
        self._plan = {}

    def passable(self, cell):
        r, c = cell
        return 0 <= r < self.grid.shape[0] and 0 <= c < self.grid.shape[1] and self.grid[r, c] >= 0

    def plan_leg(self, a, b, factor):
        """OEL planner route a -> b under a road factor. Returns the cells (including a), or None."""
        if a == b:
            return [a]
        key = (a, b, round(factor, 4))
        if key not in self._plan:
            res = planner_route(a, b, factor)
            self._plan[key] = route_cells(res) if res.solved else None
        return self._plan[key]


class Vehicle:
    """One vehicle: its cell, clock (cost units), queue of legs, the current leg and its remaining path."""

    def __init__(self, idx, cell):
        self.idx = idx
        self.cell = cell
        self.clock = 0.0
        self.legs = []          # queued legs: dicts kind ('pickup'|'deliver'), pid, goal, ready (slot or None)
        self.leg = None         # the leg in progress
        self.path = []          # remaining cells of the current leg (excluding the current cell)
        self.broken = False
        self.done = False


def slot_of(clock):
    return int(clock // SLOT)


def window_of(p):
    return int(p["window"][0]), int(p["window"][1])


def make_legs(pids, parcels, order, ready_of):
    """Pickup and delivery legs for the given parcels, in the given order."""
    legs = []
    for pid in order(pids):
        p = parcels[pid]
        legs.append({"kind": "pickup", "pid": pid, "goal": tuple(p["origin"]), "ready": ready_of(pid)})
        legs.append({"kind": "deliver", "pid": pid, "goal": tuple(p["destination"]), "ready": None})
    return legs


def c0_assign(env):
    """Fixed order, no CSP: parcels in id order, round-robin over the vehicles capable of each one."""
    caps = env.daily["capabilities"]
    assign, counter = {}, 0
    for pid, p in enumerate(env.parcels):
        capable = [v for v in range(len(caps)) if p["class"] == "standard" or p["class"] in caps[v]]
        assign[pid] = capable[counter % len(capable)]
        counter += 1
    return assign


def csp_problem(env, parcels, vehicles=None):
    """A CSP problem over the given parcel list (ids re-indexed 0..n-1), with an optional vehicle set."""
    d = env.daily
    prob = Problem(parcels, d["capabilities"], d["capacity"], d["bays"], d["horizon"], env.cost_csp, SLOT)
    if vehicles is not None:
        prob.vehicles = list(vehicles)
    return prob


def c1_assign(env):
    """CSP schedule for the day (Task 4 part 1c): the largest subset the CSP can place within the horizon.

    @return (schedule {pid: (vehicle, slot)}, reasons {pid: text} for the parcels the CSP left out)
    """
    from semester.csp.daily import largest_subset, standalone_costs
    standalone = standalone_costs(env.parcels, env.cost_csp, env.depot)
    return largest_subset(env.parcels, env.daily, env.cost_csp, env.depot, standalone)[:2]


def run_day(config, day, env):
    """Simulate one day for one configuration. Returns a dict of results and counters."""
    rng = np.random.default_rng(day_seed(day))
    n = len(env.parcels)
    st = {"delivered": {}, "unserved": set(), "intercepted": set(), "interceptions": 0, "route_cost": 0.0,
          "slips": 0, "replans": 0, "blocked_waits": 0, "reschedules": 0, "reschedule_fail": 0,
          "outage_waits": 0, "planner_fail": 0, "events_fired": []}
    caps = env.daily["capabilities"]
    vehicles = [Vehicle(v, env.depot) for v in range(len(caps))]
    st["why"], st["blk"] = {}, {}
    st["drive"] = {v.idx: 0.0 for v in vehicles}
    st["wait"] = {v.idx: 0.0 for v in vehicles}
    st["slipx"] = {v.idx: 0.0 for v in vehicles}

    # initial assignment and queues
    if config == "C0":
        assign = c0_assign(env)
        for v in vehicles:
            pids = [pid for pid, vv in assign.items() if vv == v.idx]
            v.legs = make_legs(pids, env.parcels, lambda ids: sorted(ids), lambda pid: window_of(env.parcels[pid])[0])
    else:
        schedule, left_out = c1_assign(env)
        st["unserved"].update(left_out)      # not placed by the CSP within the horizon
        st["why"].update({pid: "not placed by the CSP (left out)" for pid in left_out})
        st["sched"] = schedule
        for v in vehicles:
            mine = [pid for pid, (vv, s) in schedule.items() if vv == v.idx]
            v.legs = make_legs(mine, env.parcels,
                               lambda ids: sorted(ids, key=lambda pid: (schedule[pid][1], pid)),
                               lambda pid: schedule[pid][1])

    # rival: seeded start far from the depot, then a seeded random walk
    far = [c for c in env.reachable if abs(c[0] - env.depot[0]) + abs(c[1] - env.depot[1]) >= 15]
    rival = list(far[int(rng.integers(len(far)))])
    rival = tuple(rival)
    events = sorted(DISRUPTIONS, key=lambda e: e["slot"])
    fired = set()
    outage_window = None

    def vehicle_cells():
        return {v.cell for v in vehicles if not v.done}

    def rival_step():
        nonlocal rival
        occupied = vehicle_cells()
        opts = []
        for dr, dc in DIRS:
            nb = (rival[0] + dr, rival[1] + dc)
            if env.passable(nb) and nb not in occupied:
                opts.append(nb)
        if opts:
            rival = opts[int(rng.integers(len(opts)))]

    def check_interceptions():
        for v in vehicles:
            if v.done or v.leg is None or not v.path:
                continue
            pid = v.leg["pid"]
            if pid not in st["intercepted"] and rival in v.path:
                st["intercepted"].add(pid)
                st["interceptions"] += 1

    def mark_unserved(pid, why="other"):
        st["unserved"].add(pid)
        st["why"].setdefault(pid, why)

    def replan_current(v):
        if v.leg is None:
            return
        factor = env.factor[min(slot_of(v.clock), HORIZON - 1)] if config == "C2" else 1.0
        cells = env.plan_leg(v.cell, v.leg["goal"], factor)
        if cells is None:
            st["planner_fail"] += 1
            mark_unserved(v.leg["pid"], "failed replan (no planner route)")
            v.leg = None
            v.path = []
            return
        v.path = cells[1:]

    def reschedule(event_slot):
        """C1/C2: CSP over every parcel not yet picked up; C0: replan the current legs."""
        if config == "C0":
            for v in vehicles:
                if not v.done and v.leg is not None:
                    replan_current(v)
            return
        pool = set()
        for v in vehicles:
            for leg in v.legs:
                if leg["kind"] == "pickup" and leg["pid"] not in st["unserved"]:
                    pool.add(leg["pid"])
        for v in vehicles:
            v.legs = [leg for leg in v.legs if leg["pid"] not in pool]     # carried deliveries stay
        if not pool:
            return
        st["reschedules"] += 1
        active_clocks = [v.clock for v in vehicles if not v.done]
        t = max(event_slot, slot_of(min(active_clocks))) if active_clocks else event_slot
        sub, index = [], {}
        for pid in sorted(pool):
            a, b = window_of(env.parcels[pid])
            a = max(a, t)
            if a > b:
                mark_unserved(pid, "window closed before the reschedule")
                continue
            p = dict(env.parcels[pid])
            p["window"] = [a, b]
            p["id"] = len(sub)
            index[len(sub)] = pid
            sub.append(p)
        avail = [v.idx for v in vehicles if not v.broken]
        sol = None
        if sub and avail:
            st["resub"] = (list(sub), list(avail), t)
            sol, _ = csp_solve(csp_problem(env, sub, vehicles=avail), max_tries=20000)
            if sol is None:
                st["reschedule_fail"] += 1
                for pid in index.values():
                    mark_unserved(pid, "reschedule: no feasible placement")
                return
        fresh = {v.idx: [] for v in vehicles}
        for i, (vv, s_) in (sol or {}).items():
            fresh[vv].append((s_, index[i]))
        for v in vehicles:
            legs = []
            for s_, pid in sorted(fresh[v.idx]):
                legs += make_legs([pid], env.parcels, lambda ids: list(ids), lambda _p, s_=s_: s_)
            v.legs = v.legs + legs          # carried deliveries first, then the new pickups in slot order

    def fire(event):
        nonlocal outage_window
        st["events_fired"].append((event["slot"], event["type"]))
        if event["type"] == "vehicle_breakdown":
            target = vehicles[event["target"]]
            target.broken = True
            target.done = True
            queued = {leg["pid"] for leg in target.legs if leg["kind"] == "pickup"}
            carried = {leg["pid"] for leg in target.legs if leg["kind"] == "deliver"} - queued
            if target.leg is not None:
                carried.add(target.leg["pid"])
                target.leg = None
            for pid in carried:
                mark_unserved(pid, "vehicle breakdown (carried parcel)")
            if config == "C0":
                for pid in queued:
                    mark_unserved(pid, "vehicle breakdown (no reassignment)")
                target.legs = []
            reschedule(event["slot"])   # C1/C2: queued pickups of the broken vehicle go back into the pool
        elif event["type"] == "rival_swarm":
            for _ in range(event["target"]):
                rival_step()
            if config == "C0":
                for v in vehicles:
                    if not v.done:
                        replan_current(v)
            else:
                reschedule(event["slot"])
        elif event["type"] == "depot_outage":
            outage_window = (event["slot"] * SLOT, (event["slot"] + event["target"]) * SLOT)
            if config == "C0":
                for v in vehicles:
                    if not v.done:
                        replan_current(v)
            else:
                reschedule(event["slot"])

    def advance(v):
        """One scheduling action for vehicle v (start a leg, replan, or make one move)."""
        if v.leg is None:
            if not v.legs:
                v.done = True
                return
            leg = v.legs.pop(0)
            if leg["pid"] in st["unserved"]:
                return                           # its pickup failed or it was voided: skip the leg
            if leg["kind"] == "pickup":
                ready = leg["ready"] if leg["ready"] is not None else 0
                depart = max(v.clock, ready * SLOT)
                if outage_window and v.cell == env.depot and outage_window[0] <= depart < outage_window[1]:
                    st["outage_waits"] += 1
                    depart = outage_window[1]
                if depart >= HORIZON * SLOT:
                    mark_unserved(leg["pid"], "horizon end (departure after 800)")
                    return
                st["wait"][v.idx] += max(0.0, depart - v.clock)
                v.clock = depart
            v.leg = leg
            replan_current(v)
            if v.leg is not None and not v.path and v.cell == v.leg["goal"]:
                complete(v)
            return
        if not v.path:
            if v.cell == v.leg["goal"]:
                complete(v)
            else:
                replan_current(v)
            return
        move(v)

    def complete(v):
        leg = v.leg
        v.leg = None
        v.path = []
        if leg["kind"] == "deliver":
            st["delivered"][leg["pid"]] = slot_of(v.clock)

    def move(v):
        nxt = v.path[0]
        if rival == nxt:
            v.clock += 1.0
            st["blocked_waits"] += 1
            if v.leg is not None:
                st["blk"][v.leg["pid"]] = st["blk"].get(v.leg["pid"], 0) + 1
            return
        slipped, actual = False, nxt
        if rng.random() < env.slip:
            dr, dc = nxt[0] - v.cell[0], nxt[1] - v.cell[1]
            perp = [(v.cell[0] + dc, v.cell[1] + dr), (v.cell[0] - dc, v.cell[1] - dr)]
            perp = [c for c in perp if env.passable(c) and c != rival]
            if perp:
                actual = perp[int(rng.integers(len(perp)))]
                slipped = True
        cost = float(env.cost_map[actual])
        v.clock += cost
        st["drive"][v.idx] += cost
        st["route_cost"] += cost
        v.cell = actual
        if slipped:
            st["slips"] += 1
            st["slipx"][v.idx] += cost - float(env.cost_map[nxt])
            st["replans"] += 1
            v.path = []
        else:
            v.path = v.path[1:]
        if not v.path and v.leg is not None and v.cell == v.leg["goal"]:
            complete(v)

    # main loop: the vehicle with the smallest clock acts; then the rival moves once
    guard = 0
    while True:
        active = [v for v in vehicles if not v.done]
        if not active:
            break
        v = min(active, key=lambda x: (x.clock, x.idx))
        if v.clock >= HORIZON * SLOT:
            v.done = True
            continue
        while events and slot_of(v.clock) >= events[0]["slot"]:
            ev = events.pop(0)
            fire(ev)
        if all(x.done for x in vehicles):
            break
        advance(v)
        rival_step()
        check_interceptions()
        guard += 1
        if guard > 200000:
            raise RuntimeError("day loop did not finish")

    # every disruption fires every day (definitions.md): events the day never reached are fired now
    while events:
        fire(events.pop(0))

    # any parcel never delivered is unserved
    for pid in range(n):
        if pid not in st["delivered"]:
            st["unserved"].add(pid)
            st["why"].setdefault(pid, "horizon end (route not finished)")

    on_time = late = 0
    for pid, s in st["delivered"].items():
        a, b = window_of(env.parcels[pid])
        if s <= b and s >= a:
            on_time += 1
        elif s > b:
            late += 1
    unserved = n - on_time - late
    diag = {"why": st["why"], "blk": st["blk"], "drive": st["drive"], "wait": st["wait"],
            "slipx": st["slipx"], "delivered": st["delivered"], "sched": st.get("sched", {}),
            "clocks": {v.idx: v.clock for v in vehicles}, "resub": st.get("resub")}
    return {"diag": diag, "config": config, "day": day, "on_time": on_time, "late": late, "unserved": unserved,
            "total": on_time + late + unserved, "route_cost": st["route_cost"],
            "interceptions": st["interceptions"], "slips": st["slips"], "blocked_waits": st["blocked_waits"],
            "reschedules": st["reschedules"], "reschedule_fail": st["reschedule_fail"],
            "outage_waits": st["outage_waits"], "planner_fail": st["planner_fail"],
            "events": st["events_fired"]}


def main(day=1):
    """Run day `day` for C0, C1 and C2; print the results and the consistency check."""
    env = Env()
    print(stamp())
    print(f"day {day} seed {day_seed(day)} (BASE_SEED + 4000 + day); 43 parcels; slip {env.slip}; "
          f"rival: seeded random walk (placeholder for the OEL blocker)")
    print("road factors per slot (C2 only):", {s: round(f, 4) for s, f in env.factor.items()})
    results = {}
    for cfg_name in CONFIGS:
        t0 = time.perf_counter()
        results[cfg_name] = run_day(cfg_name, day, env)
        results[cfg_name]["seconds"] = time.perf_counter() - t0
    print()
    print(f"{'config':<6} {'on time':>8} {'late':>5} {'unserved':>9} {'route cost':>11} {'interceptions':>14} "
          f"{'slips':>6} {'blocked':>8} {'resched':>8} {'sec':>6}")
    for cfg_name in CONFIGS:
        r = results[cfg_name]
        print(f"{cfg_name:<6} {r['on_time']:>5}/43 {r['late']:>5} {r['unserved']:>9} {r['route_cost']:>11.1f} "
              f"{r['interceptions']:>14} {r['slips']:>6} {r['blocked_waits']:>8} {r['reschedules']:>8} "
              f"{r['seconds']:>6.1f}")
    print("\nconsistency check (on time + late + unserved = 43 for each configuration):")
    for cfg_name in CONFIGS:
        r = results[cfg_name]
        ok = r["total"] == 43
        print(f"  {cfg_name}: {r['on_time']} + {r['late']} + {r['unserved']} = {r['total']} -> "
              f"{'PASS' if ok else 'FAIL'}")
    print("\ndisruption events fired per configuration (slot, type):", results["C1"]["events"])
    print("outage departures delayed:", {c: results[c]["outage_waits"] for c in CONFIGS})
    print("planner failures:", {c: results[c]["planner_fail"] for c in CONFIGS},
          " reschedule failures:", {c: results[c]["reschedule_fail"] for c in CONFIGS})
    print(stamp())
    return results


if __name__ == "__main__":
    main()


def diagnose():
    """Run C1 on day 1, then print and save the per-parcel reasons and the per-vehicle time comparison."""
    from oel.stamp import stamp as _stamp
    from semester.csp.model import Problem as _Problem
    from pathlib import Path as _Path
    env = Env()
    res = run_day("C1", 1, env)
    d = res["diag"]
    import pickle
    pickle.dump({"resub": d["resub"], "sched": d["sched"]}, open(_Path(__file__).resolve().parents[2] / "semester" / "report" / "tables" / "_resub.pkl", "wb"))
    sched = d["sched"]
    caps = env.daily["capabilities"]
    prob = _Problem(env.parcels, caps, env.daily["capacity"], env.daily["bays"], env.daily["horizon"],
                    env.cost_csp, SLOT, depot=env.depot)
    lines = [_stamp(), "", "C1, day 1 (same seed as the day run). Reasons are the simulator's record at the point each parcel was lost.", ""]
    lines += ["## Per scheduled parcel", "", "| parcel | vehicle | scheduled slot | window | delivered slot | status | reason |",
              "|---|---|---|---|---|---|---|"]
    counts = {}
    for pid in sorted(sched):
        v, s = sched[pid]
        a, b = env.parcels[pid]["window"]
        dl = d["delivered"].get(pid)
        if dl is None:
            status, reason = "not delivered", d["why"].get(pid, "other")
        elif dl > b:
            status, reason = "delivered late", "delivered after window end"
        else:
            status, reason = "on time", "-"
        counts[reason] = counts.get(reason, 0) + 1
        lines.append(f"| {pid} | {v} | {s} | [{a}, {b}] | {dl if dl is not None else 'not delivered'} | {status} | {reason} |")
    lines += ["", "## Reason counts (31 scheduled parcels)", "", "| reason | parcels |", "|---|---|"]
    lines += [f"| {r} | {n} |" for r, n in sorted(counts.items(), key=lambda kv: -kv[1])]

    lines += ["", "## Per vehicle: planned (CSP model) vs simulated time", "",
              "| vehicle | parcels | planned route time (CSP) | simulated drive | simulated wait for slots | "
              "slip extra cost | simulated clock at end | planned minus (drive + wait) | blocked waits |",
              "|---|---|---|---|---|---|---|---|---|"]
    for v in range(len(caps)):
        mine = sorted((s, pid) for pid, (vv, s) in sched.items() if vv == v)
        seq = [pid for _, pid in mine]
        planned = prob.route_time(seq) if seq else 0.0
        drive, wait = d["drive"][v], d["wait"][v]
        blocked = sum(n for pid, n in d["blk"].items() if pid in seq)
        lines.append(f"| {v} | {len(seq)} | {planned:.0f} | {drive:.0f} | {wait:.0f} | {d['slipx'][v]:.0f} | "
                     f"{d['clocks'][v]:.0f} | {planned - (drive + wait):.0f} | {blocked} |")
    lines += ["", _stamp(), ""]
    text = "\n".join(lines)
    out = _Path(__file__).resolve().parents[2] / "semester" / "report" / "tables" / "c1_diagnostic.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8")
    print(text)
    print("saved:", out)


if __name__ == "__main__":
    diagnose()
