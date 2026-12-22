"""Backtracking search for the fleet CSP, written from scratch (semester Task 2).

Method:
  * Backtracking: place one parcel at a time; if no value fits, undo the last placement and try the next.
  * MRV (minimum remaining values): always place next the parcel with the fewest values still allowed.
    Ties go to the lower parcel id, so the run is deterministic.
  * Forward checking: after each placement, remove from every unplaced parcel's domain any value that
    now breaks a constraint. If some parcel is left with no values, backtrack at once instead of
    searching deeper.
"""
from __future__ import annotations

import time

from semester.csp.model import consistent_with


def forward_check(prob, assign, domains):
    """Filter the domains of unplaced parcels against the current assignment.

    @param prob: the Problem
    @param assign: partial assignment, including the parcel just placed
    @param domains: {parcel id: list of values} for the unplaced parcels
    @return the filtered domains, or None if some parcel is left with no value (a dead end)
    """
    new = {}
    for j, values in domains.items():
        if j in assign:
            continue
        kept = [val for val in values if consistent_with(prob, assign, j, val)]
        if not kept:
            return None
        new[j] = kept
    return new


class BudgetExceeded(Exception):
    """Raised when the search has tried more values than the caller allowed."""


def solve(prob, max_tries=None):
    """Find a schedule for every parcel, or report that none exists.

    @param prob: the Problem
    @param max_tries: optional limit on assignments tried; None means no limit (the daily run).
        A limit is needed for an infeasible instance, where the search could otherwise run for ever.
    @return (schedule or None, stats dict with assignments_tried, backtracks, runtime_s,
        budget_exceeded)
    """
    stats = {"assignments_tried": 0, "backtracks": 0, "runtime_s": 0.0, "budget_exceeded": False}
    assign = {}
    start = time.perf_counter()

    def search(domains):
        """Recursive search. `domains` holds the values still allowed for each unplaced parcel."""
        if len(assign) == prob.n:
            return True
        # MRV: the unplaced parcel with the fewest remaining values (ties -> lower id)
        i = min((j for j in domains if j not in assign), key=lambda j: (len(domains[j]), j))
        for value in domains[i]:
            if max_tries is not None and stats["assignments_tried"] >= max_tries:
                raise BudgetExceeded()
            stats["assignments_tried"] += 1
            if not consistent_with(prob, assign, i, value):
                continue
            assign[i] = value
            pruned = forward_check(prob, assign, domains)
            if pruned is not None and search(pruned):
                return True
            del assign[i]          # undo: this value leads to a dead end
        stats["backtracks"] += 1
        return False

    initial = {i: prob.domain(i) for i in range(prob.n)}
    try:
        solved = search(initial)
    except BudgetExceeded:
        solved = False
        stats["budget_exceeded"] = True
    stats["runtime_s"] = time.perf_counter() - start
    return (dict(assign) if solved else None), stats
