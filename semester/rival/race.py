"""Semester Task 1 part 2: the interception race rule (shared by the rival games and the day simulator).

Rule: the rival intercepts a parcel only if it can reach a cell on the vehicle's remaining planned route
no later than the vehicle reaches that cell. Ties go to the vehicle.

Timing, with the route cells ahead numbered k = 0, 1, 2, ... (route[0] is the vehicle's next cell):
  * the vehicle enters route[k] on its (k+1)-th move;
  * the rival moves once after each of our moves, so its d-th move comes after our d-th move and before
    our (k+1)-th move exactly when d <= k;
  * so the rival intercepts at route[k] when d(rival, route[k]) <= k, where d is the shortest number of
    moves over passable cells. A tie (d = k + 1) is not an interception: the vehicle gets there first.
"""
from __future__ import annotations

from collections import deque

from oel.world.problem import MOVES


def distances_from(passable, start, limit):
    """Shortest number of moves from start to every passable cell within `limit` moves (4-neighbour BFS)."""
    dist = {start: 0}
    queue = deque([start])
    while queue:
        cell = queue.popleft()
        d = dist[cell]
        if d >= limit:
            continue
        for dr, dc in MOVES.values():
            nxt = (cell[0] + dr, cell[1] + dc)
            if nxt not in dist and passable(nxt):
                dist[nxt] = d + 1
                queue.append(nxt)
    return dist


def race_intercepts(passable, rival, route):
    """True if the rival can reach some route cell no later than the vehicle (the race rule above).

    @param passable: function cell -> bool (inside the map and not a wall)
    @param rival: the rival's current cell
    @param route: the vehicle's remaining planned cells, next cell first
    @return True if the rival intercepts (wins the race to a route cell)
    """
    if not route:
        return False
    dist = distances_from(passable, rival, limit=len(route))
    for k, cell in enumerate(route):
        d = dist.get(cell)
        if d is not None and d <= k:
            return True
    return False
