"""One command that rebuilds every report figure and table.

    python run_all.py            # full run
    python run_all.py --quick    # < 5 minutes (viva live change)
    python run_all.py --quick --slip 0.5 --stop 2=14,23 --no-tunnels --no-hills
"""
import sys
import time
from collections import defaultdict

from oel.config import RESULTS_DIR, parse_cli
from oel.experiments import (cost_gap, depcache, eval_along_route, framework, fuel_reserve, heuristic_eval,
                            heuristic_scenarios, llm_eval, memory_limit, minimax_nodes, search_small,
                            slip_analysis, standin_demo, validator_fault_injection, weighted_astar, part_a,
                            tournament, tuning_sensitivity)
from oel.stamp import get_logger, stamp
from oel.world.plots import plot_elevation_map, plot_instance_map


# ---------------------------------------------------------------- what each experiment depends on
MAP = ("grid", "elevation", "start", "terrain_cost", "fuel_capacity", "fuel_burn", "stations", "depot_recharges",
       "tunnels", "tunnel_cost", "tunnel_fuel", "up_cost", "up_fuel", "regen", "use_fuel", "use_tunnels", "use_hills")
PLAN = MAP + ("stops", "fuel_reserve")
SIM = ("slip", "seed", "max_steps", "rejoin_radius", "failed_move_cost")
GAME = ("rival_policy", "rival_depth", "agent_depth", "near_agent", "near_path", "stall_limit")
SEARCH_CODE = ("oel/search", "oel/world", "oel/config.py", "oel/experiments/stats.py")
RUNNER = SEARCH_CODE + ("oel/experiments/framework.py", "oel/experiments/small_instances.py",
                        "oel/experiments/routes.py")
GAMES = SEARCH_CODE + ("oel/game", "oel/experiments/games.py")


def _code(base, name: str) -> tuple:
    return base + (f"oel/experiments/{name}.py",)


def _experiment(module, fields, base, reduced_n=None, takes_reduced=True,
                full_only=False) -> "depcache.Experiment":
    name = module.__name__.rsplit(".", 1)[-1]
    run = module.run
    if reduced_n is not None and not takes_reduced:   # it already reduces itself under --quick
        run = lambda cfg, log, reduced=False: module.run(cfg, log)             # noqa: E731
    return depcache.Experiment(name, run, fields, _code(base, name), reduced_n, full_only)


EXPERIMENTS = [
    _experiment(standin_demo, PLAN + SIM + GAME, GAMES),                 # the demo run
    _experiment(fuel_reserve, MAP + ("stops",) + SIM + GAME, GAMES, "8"),
    _experiment(search_small, MAP, RUNNER),
    _experiment(heuristic_eval, MAP + ("stops",), RUNNER, "1 map, fast planners only"),
    # two side studies of Part B (35-50 s each, nothing depends on them): full mode only
    _experiment(weighted_astar, PLAN, RUNNER, full_only=True),
    _experiment(memory_limit, MAP + ("fuel_reserve",), RUNNER, full_only=True),
    # (the 30 scenarios re-draw the stops, so a moved stop does not change them)
    # full mode only in quick (decision 2026-12-18): ~60-80 s after a live change; reused when unchanged
    _experiment(heuristic_scenarios, MAP + ("fuel_reserve",), RUNNER, None, False, full_only=True),
    # placeholder rival + plain replanner: minutes per game at high slip, so full mode only
    _experiment(eval_along_route, PLAN + SIM, GAMES, full_only=True),
    _experiment(minimax_nodes, PLAN + ("rival_depth",), GAMES, "10 positions, depths 2-4"),
    # Part C tuning: one-at-a-time sensitivity of the agent's eight weights (quick: 8 games per setting;
    # full: 20 and writes the tuned weights that the tournament uses)
    # full mode only in quick (decision 2026-12-18): 200-300 s after a live change; reused when unchanged
    _experiment(tuning_sensitivity, PLAN + SIM + GAME, GAMES, None, full_only=True),
    # Part C tournament: three agents; quick = 8 games per row, patient rival only; full = 100 games per
    # row, both opponents. Depends on the tuned weights file, so a retune reruns it.
    depcache.Experiment("tournament", tournament.run, PLAN + SIM + GAME,
                        GAMES + ("oel/experiments/tuning_sensitivity.py", "oel/experiments/tournament.py",
                                 "results/tables/tuned_weights.json"), "8 games per row"),
    # (the sweep sets its own slip values, so --slip reuses it)
    # slip is declared: the full run's rival comparison plays games at the live slip (the sweep sets its own)
    _experiment(slip_analysis, PLAN + ("slip", "seed", "max_steps", "rejoin_radius", "failed_move_cost") + GAME,
                GAMES, "4"),
    _experiment(cost_gap, PLAN + SIM + GAME, GAMES, "8"),
    depcache.Experiment("part_a", part_a.run, MAP, ("oel/world/grid.py", "oel/experiments/part_a.py",
                                                     "oel/config.py"), None),
]


def output_summary(since: float) -> str:
    """Every file under results/ written during this run, grouped by folder. Figures and
    tables are listed by name; folders with many files (logs, LLM traces) are counted."""
    groups = defaultdict(list)
    for path in sorted(RESULTS_DIR.rglob("*")):
        if path.is_file() and path.name != ".gitkeep" and path.stat().st_mtime >= since:
            groups[path.parent.relative_to(RESULTS_DIR).as_posix()].append(path.name)
    lines = [f"output files written in this run: {sum(len(v) for v in groups.values())}"]
    for folder in sorted(groups):
        names = groups[folder]
        where = "results/" if folder == "." else f"results/{folder}/"
        if folder in ("figures", "tables") or len(names) <= 6:
            lines.append(f"  {where} ({len(names)}): " + ", ".join(names))
        else:
            lines.append(f"  {where} ({len(names)} files)")
    return "\n".join(lines)


def main(argv=None):
    t0 = time.perf_counter()
    started = time.time() - 1   # wall clock, for "files written during this run"
    try:
        cfg = parse_cli(argv)
    except ValueError as err:   # bad live-change value: short message, no traceback
        sys.exit(f"Invalid option: {err}")
    log = get_logger("run_all")
    log.info("config:\n" + cfg.summary())

    # ------------------------------------------------------------ maps (Turn 1)
    log.info("saved %s", plot_instance_map(cfg).name)
    log.info("saved %s", plot_elevation_map(cfg).name)

    # ------------------------------------------------------------ the slow experiments
    # Each one declares what it depends on. --quick reuses the saved results of an experiment whose
    # inputs (config values + code) didn't change, and recomputes the others, some in a REDUCED
    # form (*_quick files, stamped "QUICK, n=..."). Full mode recomputes everything.
    framework.LIVE = bool(cfg.overrides)
    status = {}
    for exp in EXPERIMENTS:
        status[exp.name] = depcache.run_experiment(exp, cfg, log)
        log.info("== %s: %s", exp.name, status[exp.name])

    # ------------------------------------------------------------ Part A (Turn 4: M. Rayyan)
    # cost-map benchmark (NumPy vs loop, 3 sizes), PEAS, environment classification, agent type
    # (~5 s; the table of PEAS / environment / agent type is cached like the others)

    # ------------------------------------------------------------ Part D (Turn 1: M. Arsal Saeed)
    # LLM dispatcher: 20 requests x (direct, LLM, LLM + validation). Replays the committed LLM
    # and plan caches (no API key needed, a few seconds); --live calls Groq on a cache miss.
    llm_eval.run(cfg, log)
    # validator fault injection: 18 gold calls x 10 corruptions, no API. The full run computes it
    # (~15-25 min); --quick reuses the cached results (seconds) or skips if the config changed.
    validator_fault_injection.run(cfg, log, compute=not cfg.quick)

    # ------------------------------------------------------------ Part E (Turn 1: M. Arsal Saeed)
    # The Streamlit UI (streamlit run ui/app.py) shows everything above; it needs no extra outputs.

    log.info("%s", output_summary(started))
    log.info("experiments reused / recomputed:\n%s",
             "\n".join(f"  {name:20s} {what}" for name, what in status.items()))
    log.info("total runtime %.2f s", time.perf_counter() - t0)
    print(stamp())


if __name__ == "__main__":
    main(sys.argv[1:])
