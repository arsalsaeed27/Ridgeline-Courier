"""Part A: the cost-map benchmark (NumPy vs a Python loop), PEAS, environment classification and
the agent type. Everything is written through oel.stamp (tables, figures), so every output carries
the group stamp and the instance.

    python -m oel.experiments.part_a

Benchmark sizes (cost map = path cost of entering each cell):
  20 x 20    our map, top-left corner (the real terrain and blocked cells)
  40 x 40    our full map (the real instance)
  160 x 160  our map tiled 4 x 4 (a synthetic larger city: the same terrain pattern, repeated)
Each size is checked: the loop and the NumPy version must give exactly the same array.
Timing: time.perf_counter, best of several repeats (the minimum is the least disturbed run).
"""
from __future__ import annotations

import time

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from oel.config import load_config
from oel.stamp import get_logger, save_fig, save_table
from oel.world.grid import build_cost_map, build_cost_map_loop

SIZES = [("20 x 20 (our map, corner)", 20, 1), ("40 x 40 (our map, full)", 40, 1),
         ("160 x 160 (our map tiled 4x4)", 40, 4)]
REPEATS = {"numpy": 200, "loop": 7}


def grid_of(cfg, size: int, tiles: int) -> np.ndarray:
    base = cfg.grid if size == 40 else cfg.grid[:size, :size]
    return np.tile(base, (tiles, tiles))


def best_time(fn, repeats: int) -> float:
    best = float("inf")
    for _ in range(repeats):
        t0 = time.perf_counter()
        fn()
        best = min(best, time.perf_counter() - t0)
    return best


def benchmark(cfg) -> pd.DataFrame:
    rows = []
    for label, size, tiles in SIZES:
        grid = grid_of(cfg, size, tiles)
        fast = build_cost_map(grid, cfg.terrain_cost)
        slow = build_cost_map_loop(grid, cfg.terrain_cost)
        same = bool(np.array_equal(fast, slow))
        t_np = best_time(lambda: build_cost_map(grid, cfg.terrain_cost), REPEATS["numpy"])
        t_loop = best_time(lambda: build_cost_map_loop(grid, cfg.terrain_cost), REPEATS["loop"])
        rows.append({"grid": label, "cells": grid.size, "numpy_ms": round(1000 * t_np, 3),
                     "loop_ms": round(1000 * t_loop, 2), "speedup": round(t_loop / t_np, 1),
                     "identical_output": same})
    return pd.DataFrame(rows)


def plot(df: pd.DataFrame):
    fig, ax = plt.subplots(figsize=(7.5, 4.6))
    ax.plot(df.cells, df.loop_ms, marker="s", lw=2, color="#f47230", label="Python loop")
    ax.plot(df.cells, df.numpy_ms, marker="o", lw=2, color="#257de0", label="NumPy lookup")
    for x, y in zip(df.cells, df.loop_ms):
        ax.annotate(f"{y:.2f} ms", (x, y), textcoords="offset points", xytext=(0, 8), ha="center", fontsize=8)
    for x, y in zip(df.cells, df.numpy_ms):
        ax.annotate(f"{y:.3f} ms", (x, y), textcoords="offset points", xytext=(0, -14), ha="center", fontsize=8)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("grid cells (log scale)")
    ax.set_ylabel("time to build the cost map, ms (log scale)")
    ax.set_title("Cost map: NumPy lookup vs Python loop (best of repeats)", fontsize=10)
    ax.grid(color="#e4e3df", lw=0.7)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.legend(frameon=False)
    fig.tight_layout(rect=(0, 0, 1, 0.97))
    path = save_fig(fig, "partA_cost_map_benchmark")
    plt.close(fig)
    return path


PEAS = pd.DataFrame([
    ("Performance", "parcels delivered (5 of 5 wins); path cost and fuel paid; no stranding; finish within 600 steps",
     "a win is worth most; a draw (step limit) and a stranding (no legal move) are both failures"),
    ("Environment", "a 40x40 city: terrain (road, grass, mud, ford), blocked cells, 4 charging stations, the depot "
     "(recharges), 3 teleport tunnels, hills (heights 0-9), 5 stops, and a rival blocker robot",
     "the real instance 38bfda97; a moved stop or a switched twist is a live change"),
    ("Actuators", "move N / S / E / W, jump through a tunnel, wait one step", "each move costs terrain + climb, "
     "burns fuel (regen on descent); a slip turns a move 90 degrees with probability 0.25"),
    ("Sensors", "own cell, fuel, delivered flags (from the map and the simulator); the rival's cell (it is in view "
     "of the game window)", "the map and the terrain costs are known in advance; the slip is not seen until after the move"),
], columns=["PEAS", "description", "note"])

ENVIRONMENT = pd.DataFrame([
    ("observable", "fully observable", "our state (cell, fuel, delivered) and the rival's cell are known at every step"),
    ("deterministic / stochastic", "stochastic", "a move slips with probability 0.25; the rival is deterministic given the state"),
    ("episodic / sequential", "sequential", "each move changes the fuel, the position and the future route"),
    ("static / dynamic", "dynamic", "the rival moves after every step of ours; the planner's map is static, so it replans"),
    ("discrete / continuous", "discrete", "40x40 cells, a finite set of moves, integer fuel and height"),
    ("single / multi-agent", "multi-agent, competitive", "the rival wants to stop us (zero-sum on our evaluation)"),
    ("known / unknown", "known", "the map, the costs, the fuel rules, the slip probability and the rival's policy are known"),
], columns=["dimension", "classification", "why"])

AGENT_TYPE = pd.DataFrame([
    ("model-based", "yes", "a model of the map, fuel, hills and tunnels (DeliveryProblem) and of the slip"),
    ("goal-based", "yes", "A* plans a route that delivers every stop; the goal is the delivered mask"),
    ("utility-based", "yes, for the game", "the window game scores positions with a weighted evaluation (utility); "
     "Alpha-Beta chooses the move with the best worst case"),
    ("learning", "no", "no parameter is learned from experience; the evaluation weights are tuned offline on seeds"),
    ("reflex", "only as a fallback", "when the plan is blocked, the agent waits or replans from the state it sees"),
], columns=["agent type", "used", "what it is in our agent"])


def run(cfg, log):
    t0 = time.perf_counter()
    df = benchmark(cfg)
    save_table(df, "partA_cost_map_benchmark")
    plot(df)
    save_table(PEAS, "partA_peas")
    save_table(ENVIRONMENT, "partA_environment")
    save_table(AGENT_TYPE, "partA_agent_type")
    log.info("Part A (%.1f s):\n%s", time.perf_counter() - t0, df.to_string(index=False))
    assert df.identical_output.all(), "the loop and NumPy cost maps differ"
    return df


if __name__ == "__main__":
    run(load_config(), get_logger("part_a"))
