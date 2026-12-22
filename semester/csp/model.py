"""Fleet-scheduling CSP model (semester Task 2).

Variables: one (vehicle, slot) value per parcel. A partial assignment is a dict {parcel_id: (vehicle, slot)}.

Each constraint is a function that returns True or False. The six constraints from the brief:

  (a) window_ok    the delivery slot lies inside the parcel's time window
  (b) capable_ok   special parcels only go to vehicles with that capability
  (c) capacity_ok  at most vehicle_capacity parcels per vehicle per slot
  (d) drive_ok     consecutive parcels of one vehicle have enough drive time between them: the
                   parcel's own origin -> destination trip plus the leg to the next origin
  (e) depot_ok     at most `bays` vehicles leave the depot in the same slot
  (f) twist_ok     the twist rule (see below)
  (g) route_ok     each vehicle's total route time (depot -> first origin, every origin -> destination
                   trip, every destination -> next origin) is at most horizon x slot length (800)

Choices made here (also printed by daily.py):
  * SLOT_LENGTH = 100 OEL cost units of drive time per slot. A leg that starts in one slot and ends
    `k` slots later may take up to SLOT_LENGTH * max(1, k) cost units; same-slot legs get one slot.
  * (d) uses the OEL cost function through `cost(a, b)`. A leg is from the previous parcel's
    destination to the next parcel's origin, in the order (slot, parcel id).
  * (e) the brief's depot limit is taken to be the `charging_bays` value of the instance (2).
    A vehicle "uses the depot" in a slot when it carries at least one parcel in that slot.
  * (f) twist rule: a vehicle may not carry more parcels than its capacity while its fuel is below
    the reserve, unless it is at a charging bay. The CSP has no fuel model, so fuel is taken as
    above the reserve unless a caller supplies `fuel_below_reserve`. Because (c) already caps the
    count at capacity, this rule can never fail on its own (see the output of daily.py).
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PARCELS_PATH = ROOT / "semester" / "data" / "parcels_38bfda97.json"
PROJECT_PATH = ROOT / "semester" / "data" / "semester_38bfda97.json"

SLOT_LENGTH = 100       # drive-time budget per slot, in OEL cost units (our choice)


def load_daily():
    """Read the daily instance: parcels, vehicle capabilities, capacity, depot bays and horizon."""
    project = json.loads(PROJECT_PATH.read_text(encoding="utf-8"))["project_extension"]
    parcels = json.loads(PARCELS_PATH.read_text(encoding="utf-8"))["parcel_list"]
    return {
        "parcels": parcels,
        "capabilities": [set(c) for c in project["vehicle_capabilities"]],
        "capacity": project["vehicle_capacity"],
        "bays": project["charging_bays"],
        "horizon": project["horizon_slots"],
    }


class Problem:
    """The CSP: the parcels, the fleet, the limits and the drive-cost function.

    `cost(a, b)` returns the drive cost from cell a to cell b. In the daily run it is the OEL
    planner via semester/api.py; the tests pass a simple stand-in.
    """

    def __init__(self, parcels, capabilities, capacity, bays, horizon, cost, slot_length=SLOT_LENGTH,
                 depot=None):
        """Store the instance and the drive-cost function.

        @param parcels: list of parcel dicts (id, origin, destination, class, window)
        @param capabilities: one set of capabilities per vehicle
        @param capacity: parcels per vehicle per slot (constraint c)
        @param bays: vehicles allowed to leave the depot in one slot (constraint e)
        @param horizon: number of slots in the day
        @param cost: function cost(a, b) -> drive cost between two cells
        @param slot_length: drive-time budget per slot (constraint d)
        @param depot: start cell of every route, or None (then the depot leg is not counted in (g))
        """
        self.parcels = parcels
        self.capabilities = capabilities
        self.capacity = capacity
        self.bays = bays
        self.horizon = horizon
        self.cost = cost
        self.slot_length = slot_length
        self.depot = None if depot is None else tuple(depot)
        self.n = len(parcels)
        self.vehicles = range(len(capabilities))
        self._legs = {}
        self._trips = {}
        self._depot_legs = {}

    def domain(self, i):
        """All (vehicle, slot) values parcel i may take on its own, before any other parcel is placed.

        Uses constraints (a) and (b) only, so it is the starting domain for the search.
        """
        values = []
        for slot in range(self.horizon):
            for v in self.vehicles:
                if window_ok(self, i, slot) and capable_ok(self, i, v):
                    values.append((v, slot))
        return values

    def leg_cost(self, i, j):
        """Drive cost from parcel i's destination to parcel j's origin, memoised (OEL cost is slow)."""
        key = (i, j)
        if key not in self._legs:
            self._legs[key] = self.cost(tuple(self.parcels[i]["destination"]),
                                        tuple(self.parcels[j]["origin"]))
        return self._legs[key]

    def trip(self, i):
        """Drive cost of parcel i's own trip, origin -> destination (memoised)."""
        if i not in self._trips:
            self._trips[i] = self.cost(tuple(self.parcels[i]["origin"]), tuple(self.parcels[i]["destination"]))
        return self._trips[i]

    def depot_leg(self, j):
        """Drive cost from the depot to parcel j's origin (memoised); 0 if the problem has no depot."""
        if self.depot is None:
            return 0.0
        if j not in self._depot_legs:
            self._depot_legs[j] = self.cost(self.depot, tuple(self.parcels[j]["origin"]))
        return self._depot_legs[j]

    def route_time(self, seq):
        """Total route time of one vehicle that serves the parcels in `seq`, in order:
        depot -> first origin, each trip, each destination -> next origin."""
        if not seq:
            return 0.0
        t = self.depot_leg(seq[0])
        for k, i in enumerate(seq):
            t += self.trip(i)
            if k + 1 < len(seq):
                t += self.leg_cost(i, seq[k + 1])
        return float(t)

    @property
    def route_limit(self):
        """Largest route time a vehicle may have: horizon x slot length (800 in our instance)."""
        return self.horizon * self.slot_length


# ---- constraints. Each takes the trial assignment (which includes the candidate) ----

def window_ok(prob, i, slot):
    """(a) The slot lies inside parcel i's window [first, last], inclusive.

    @param prob: the Problem
    @param i: parcel id
    @param slot: the slot being tried
    @return True if the slot is inside the window
    """
    first, last = prob.parcels[i]["window"]
    return first <= slot <= last


def capable_ok(prob, i, v):
    """(b) A standard parcel can go to any vehicle; a special parcel only to a vehicle with its class.

    @param prob: the Problem
    @param i: parcel id
    @param v: vehicle index
    @return True if vehicle v may carry parcel i
    """
    cls = prob.parcels[i]["class"]
    return cls == "standard" or cls in prob.capabilities[v]


def capacity_ok(prob, trial, v, slot):
    """(c) Vehicle v carries at most `capacity` parcels in `slot`.

    @param prob: the Problem
    @param trial: partial assignment {parcel id: (vehicle, slot)}, including the candidate
    @param v: vehicle index
    @param slot: slot index
    @return True if the count is within capacity
    """
    count = sum(1 for (vv, ss) in trial.values() if vv == v and ss == slot)
    return count <= prob.capacity


def drive_ok(prob, trial, v):
    """(d) For vehicle v's parcels in (slot, id) order, each leg fits in its drive-time budget.

    The budget for a leg from slot s1 to slot s2 is slot_length * max(1, s2 - s1), so a leg
    inside one slot still has one slot of time.

    @param prob: the Problem
    @param trial: partial assignment including the candidate
    @param v: vehicle index whose sequence is checked
    @return True if every leg of vehicle v fits its budget
    """
    seq = sorted((s, i) for i, (vv, s) in trial.items() if vv == v)
    for (s1, i1), (s2, i2) in zip(seq, seq[1:]):
        budget = prob.slot_length * max(1, s2 - s1)
        # the parcel's own trip (origin -> destination) must fit in the same budget as the leg after it
        if prob.trip(i1) + prob.leg_cost(i1, i2) > budget:
            return False
    return True


def route_ok(prob, trial, v):
    """(g) Vehicle v's total route time, in (slot, id) order, is at most horizon x slot length.

    @param prob: the Problem
    @param trial: partial assignment including the candidate
    @param v: vehicle index
    @return True if the vehicle's route fits in the horizon
    """
    seq = [i for _, i in sorted((s, i) for i, (vv, s) in trial.items() if vv == v)]
    return prob.route_time(seq) <= prob.route_limit + 1e-9


def depot_ok(prob, trial, slot):
    """(e) At most `bays` distinct vehicles carry parcels in `slot` (they leave the depot in that slot).

    @param prob: the Problem
    @param trial: partial assignment including the candidate
    @param slot: slot index
    @return True if the number of vehicles using the depot in slot is within the bays
    """
    vehicles = {v for (v, s) in trial.values() if s == slot}
    return len(vehicles) <= prob.bays


def twist_ok(prob, trial, v, slot, fuel_below_reserve=None):
    """(f) Over capacity while fuel is below the reserve is not allowed, unless at a charging bay.

    @param prob: the Problem
    @param trial: partial assignment including the candidate
    @param v: vehicle index
    @param slot: slot index
    @param fuel_below_reserve: optional function (v, slot) -> bool; None means fuel is above the reserve
    @return True unless the vehicle is over capacity while its fuel is below the reserve
    """
    count = sum(1 for (vv, ss) in trial.values() if vv == v and ss == slot)
    if count <= prob.capacity or fuel_below_reserve is None:
        return True
    return not fuel_below_reserve(v, slot)


def consistent_with(prob, assign, i, value):
    """True if giving parcel i the value (v, slot) keeps all six constraints true.

    The check only needs to look at vehicle v and slot `slot`: those are the only things the new
    value can change, so this is cheaper than rechecking the whole schedule.

    @param prob: the Problem
    @param assign: current partial assignment (must not contain i)
    @param i: parcel id being placed
    @param value: (vehicle, slot) to try
    @return True if the extended assignment is still consistent
    """
    v, slot = value
    if not (window_ok(prob, i, slot) and capable_ok(prob, i, v)):
        return False
    trial = {**assign, i: value}
    return (capacity_ok(prob, trial, v, slot)
            and drive_ok(prob, trial, v)
            and route_ok(prob, trial, v)
            and depot_ok(prob, trial, slot)
            and twist_ok(prob, trial, v, slot))
