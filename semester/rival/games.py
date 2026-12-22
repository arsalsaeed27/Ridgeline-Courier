"""Semester Task 1: 30 games of the adapted rival against one vehicle on its planned route (part 1, step 4).

Game rules (the brief does not define win, draw or loss; these are OUR definitions, stated in definitions.md):
  * our vehicle follows the OEL planner's route from the depot through the five stops (fuel reserve 0);
  * it slips with the instance's slip probability (a perpendicular step); after a slip it plans again to the
    next undelivered stop from its new cell;
  * rival type BLOCKER, search depth from the OEL instance (cfg.rival_depth = 6): ASSUMPTION, see window.py;
  * the rival starts at a seeded reachable cell at least 15 cells (Manhattan) from the depot and moves after
    each of our steps with semester/rival/window.py (7x7 window, Alpha-Beta at the instance's rival depth);
  * RIVAL WIN: the race rule holds (semester/rival/race.py): the rival can reach a cell on the vehicle's
    remaining planned route no later than the vehicle does (ties go to the vehicle);
  * VEHICLE WIN: all five stops are delivered without an interception;
  * DRAW: neither, after 600 steps.
Wilson 95% interval for the rival's win rate (z = 1.96).

Run:  venv\\Scripts\\python.exe -m semester.rival.games
"""
from __future__ import annotations

import math
import time
from pathlib import Path

import numpy as np

from oel.config import BASE_SEED, load_config
from oel.stamp import stamp
from oel.world.problem import MOVES
from semester import api
from semester.csp.parcels import reachable_cells
from semester.risk.riskcost import route_cells
from semester.rival.race import race_intercepts
from semester.rival.window import rival_move
from semester.sim.day import Env

ROOT = Path(__file__).resolve().parents[2]
TABLE = ROOT / "semester" / "report" / "tables" / "rival_games_v2.md"
N_GAMES = 30
MAX_STEPS = 600
SEED = BASE_SEED + 5000          # the semester's Task 1 seed range (the OEL uses +2000 and +3000 elsewhere)


def wilson(k, n, z=1.96):
    """Wilson score interval for k successes out of n."""
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (c - h, c + h)


def plan_to(env, start, goal):
    """OEL planner route from start to goal (cells, including start), or None."""
    res = api.plan(start, [goal])
    return route_cells(res) if res.solved else None


def play(env, rng, cfg, stops, depot, rival_start):
    """One game. Returns a dict with the outcome and counts."""
    remaining = list(stops)
    cell = depot
    rival = rival_start
    path = []                       # cells still ahead on the current leg (excluding the current cell)
    goal = None
    replans = slips = steps = 0
    result = None
    while True:
        if steps >= MAX_STEPS:
            result = "draw"
            break
        if not path:
            if not remaining:
                result = "vehicle"
                break
            goal = remaining[0]
            if cell == goal:
                remaining.pop(0)
                continue
            route = plan_to(env, cell, goal)
            if route is None:
                result = "draw"
                break
            path = route[1:]
        nxt = path[0]
        steps += 1
        if rival == nxt:
            pass                      # blocked by the rival: wait a turn
        else:
            actual = nxt
            if rng.random() < cfg.slip:
                dr, dc = nxt[0] - cell[0], nxt[1] - cell[1]
                perp = [(cell[0] + dc, cell[1] + dr), (cell[0] - dc, cell[1] - dr)]
                perp = [c for c in perp if env.passable(c) and c != rival and env.step_cost(cell, c) is not None]
                if perp:
                    actual = perp[int(rng.integers(len(perp)))]
                    slips += 1
            if actual == nxt:
                cell = nxt
                path = path[1:]
            else:
                cell = actual
                path = []             # plan again from the new cell
                replans += 1
                if cell == goal:
                    path = []
                    remaining.pop(0)
        # the rival moves after our step
        rival_before = rival
        move = rival_move(env.ctx, cfg, cell, path if path else ([goal] if goal else []), rival,
                          cfg.rival_depth)
        if move is not None:
            dr, dc = MOVES[move]
            nb = (rival[0] + dr, rival[1] + dc)
            if env.passable(nb) and nb != cell:
                rival = nb
        if path and race_intercepts(env.passable, rival, path):
            result = "rival"
            break
        if not path and cell == goal and remaining and remaining[0] == goal:
            remaining.pop(0)
    return {"outcome": result, "steps": steps, "replans": replans, "slips": slips}


def main():
    env = Env()
    cfg = env.cfg
    depot = tuple(cfg.start)
    stops = [tuple(s) for s in cfg.stops]
    cells = reachable_cells(env.grid.tolist(), depot)
    rng = np.random.default_rng(SEED)
    far = [c for c in cells if abs(c[0] - depot[0]) + abs(c[1] - depot[1]) >= 15]
    t0 = time.perf_counter()
    games = []
    for g in range(N_GAMES):
        start = far[int(rng.integers(len(far)))]
        games.append(play(env, rng, cfg, stops, depot, start))
        print(f"game {g + 1:>2}: {games[-1]}", flush=True)
    elapsed = time.perf_counter() - t0
    rival_wins = sum(1 for g in games if g["outcome"] == "rival")
    vehicle_wins = sum(1 for g in games if g["outcome"] == "vehicle")
    draws = sum(1 for g in games if g["outcome"] == "draw")
    lo, hi = wilson(rival_wins, N_GAMES)
    total_replans = sum(g["replans"] for g in games)
    lines = [stamp(), "", f"30 games, seed {SEED}. Rival: BLOCKER, search depth {cfg.rival_depth}, both taken from "
             f"the OEL instance (ASSUMPTION: the semester instance file names no rival type or depth). "
             f"7x7 window around the vehicle, Alpha-Beta. Slip {cfg.slip}. Game rules as stated in "
             f"semester/rival/games.py (race rule for interception; ties to the vehicle).", "",
             "| outcome | games |", "|---|---|",
             f"| rival wins (interception) | {rival_wins} |",
             f"| vehicle wins (all stops, no interception) | {vehicle_wins} |",
             f"| draws (600-step limit) | {draws} |", "",
             f"Steps per game: mean {sum(g['steps'] for g in games) / N_GAMES:.1f}, "
             f"min {min(g['steps'] for g in games)}, max {max(g['steps'] for g in games)}.",
             f"Replans per game: mean {total_replans / N_GAMES:.2f}.", "",
             f"Rival win rate: {rival_wins / N_GAMES:.3f}, Wilson 95% interval [{lo:.3f}, {hi:.3f}].",
             f"Interceptions (games ending in an interception): {rival_wins}.",
             f"Replans: {total_replans} in total over {N_GAMES} games (slip replans).", "",
             f"Run time: {elapsed / 60:.1f} min.", "", stamp(), ""]
    TABLE.parent.mkdir(parents=True, exist_ok=True)
    TABLE.write_text("\n".join(lines), encoding="utf-8")
    print("\n" + "\n".join(lines))
    print("saved:", TABLE)


if __name__ == "__main__":
    main()
