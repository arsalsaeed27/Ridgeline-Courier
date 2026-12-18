"""Part C: the Alpha-Beta blocker, our decision loop and the game classification."""
import dataclasses

import numpy as np
import pytest

from oel.config import parse_cli
from oel.experiments.games import game_row, play
from oel.game.agent import AgentSettings, run_agent
from oel.game.minimax import choose_move
from oel.game.rival import RIVALS, alphabeta_blocker, make_simulator, rival_state
from oel.game.window import WAIT, Game
from oel.search.registry import default_planner
from oel.world.problem import DeliveryProblem


@pytest.fixture(scope="module")
def cfg():
    return parse_cli([])


@pytest.fixture(scope="module")
def game(cfg):
    """One game against the blocker, recording every position it was asked about."""
    seen = []

    def spy(sim):
        move = alphabeta_blocker(sim)
        state = rival_state(sim)
        seen.append((state, move, sim.cell, sim.rival_pos, sim.rival_target(move) if move else sim.rival_pos))
        return move

    problem = DeliveryProblem(cfg)
    sim = make_simulator(cfg, problem, np.random.default_rng(cfg.seed), "alphabeta_blocker")
    sim.rival_policy = spy
    run = run_agent(sim, default_planner(problem).actions, AgentSettings.from_config(cfg))
    return run, sim, seen


def test_calm_world_follows_the_plan_at_the_planned_cost(cfg):
    calm = dataclasses.replace(cfg, slip=0.0)
    problem = DeliveryProblem(calm)
    plan = default_planner(problem)
    sim = make_simulator(calm, problem, np.random.default_rng(1), "none")
    run = run_agent(sim, plan.actions)
    assert run.report.outcome == "win"
    assert run.report.total_cost == run.report.planned_cost == plan.cost
    assert [e["intended"] for e in run.log] == plan.actions
    assert run.report.replans == [] and run.triggers == 0


def test_no_rival_runs_use_the_same_random_numbers(cfg):
    """Placing the rival uses one draw; a run without a rival must use it too."""
    draws = []
    for rival in ("none", "greedy_blocker"):
        rng = np.random.default_rng(5)
        make_simulator(cfg, DeliveryProblem(cfg), rng, rival)
        draws.append(rng.random())
    assert draws[0] == draws[1]


def test_neither_robot_enters_the_other_cell(game):
    _run, sim, seen = game
    assert seen
    for entry in sim.timeline:
        assert entry["rival"] is None or entry["cell"] != entry["rival"]
    for _state, _move, agent, before, after in seen:
        assert after != agent and abs(after[0] - before[0]) + abs(after[1] - before[1]) <= 1


def test_blocker_move_is_choose_move_on_the_same_window_state(cfg, game):
    _run, _sim, seen = game
    inside = [(s, move) for s, move, *_ in seen if Game(s).in_window(s.rival)]
    assert inside
    for state, move in inside[::max(len(inside) // 25, 1)]:
        expected = choose_move(state, cfg.rival_depth)[0]
        assert move == (None if expected == WAIT else expected)
        assert state.to_move == "rival"


def test_same_seed_same_game(cfg):
    settings = AgentSettings.from_config(cfg)
    a, _ = play(cfg, cfg.seed + 5, "alphabeta_blocker", settings)
    b, _ = play(cfg, cfg.seed + 5, "alphabeta_blocker", settings)
    assert a.log == b.log and a.report.outcome == b.report.outcome


def test_every_replan_is_logged_with_its_type(game):
    run, _sim, _seen = game
    kinds = {r["kind"] for r in run.report.replans}
    assert kinds <= {"rejoin", "full", "full_no_reserve", "game_override", "detour"}
    assert run.report.n_full == sum(r["kind"].startswith("full") for r in run.report.replans)


def test_deadlock_rule_only_acts_when_switched_on(cfg):
    on = game_row(cfg, cfg.seed, "alphabeta_blocker", AgentSettings.from_config(cfg))
    off = game_row(cfg, cfg.seed, "alphabeta_blocker", AgentSettings.from_config(cfg, anti_stall=False))
    assert off["detours"] == 0 and on["detours"] > 0


def test_games_not_won_get_a_category_and_a_cause(cfg):
    for i in range(3):
        row = game_row(cfg, cfg.seed + i, "alphabeta_blocker", AgentSettings.from_config(cfg))
        if row["outcome"] != "win":
            assert row["category"] in ("deadlock (waiting)", "fuel or detour loop", "other")
            assert row["cause"]


def test_rival_registry(cfg):
    assert set(RIVALS) == {"none", "greedy_blocker", "alphabeta_blocker", "alphabeta_blocker_patient"}
    assert parse_cli(["--rival", "greedy_blocker"]).rival_policy == "greedy_blocker"
    assert make_simulator(cfg, DeliveryProblem(cfg), np.random.default_rng(0), "none").rival_pos is None
