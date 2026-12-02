"""Part C: the window game and Minimax (Turn 3, session 1 code; tests recreated in session 2)."""
import math

import pytest

from oel.config import parse_cli
from oel.game import positions as P
from oel.game.minimax import choose_move, effective_branching_factor, minimax
from oel.game.state import is_terminal
from oel.game.window import DELIVERY_BONUS, DELIVERY_DELAY_PENALTY, WAIT, Game

# depth from which each hand-made position must be right: "wait in the corridor" needs 3 plies
# (our move, the rival's, ours) to see that walking away gains nothing
FIRST_CORRECT_DEPTH = {"deliver now": 2, "blocker in a corridor, no way round": 3,
                       "blocker on the next cell, equal way round": 2}


@pytest.fixture(scope="module")
def cfg():
    return parse_cli([])


@pytest.fixture(scope="module")
def positions(cfg):
    return P.sampled_positions(cfg, 50)


@pytest.fixture(scope="module")
def hand(cfg):
    return {name: (state, correct) for name, state, correct, _why in P.hand_made_positions(cfg)}


def plain_value(game, s, depth):
    """An independent, minimal Minimax to check ours against."""
    if depth == 0 or game.is_terminal(s)[0]:
        return game.evaluate(s)
    values = [plain_value(game, game.result(s, m), depth - 1) for m in game.moves(s)]
    return max(values) if s.to_move == "agent" else min(values)


def test_minimax_matches_a_plain_implementation(positions):
    for s in positions[:10]:
        game = Game(s)
        move, value, stats = minimax(game, s, 3)
        assert value == plain_value(game, s, 3)
        assert plain_value(game, game.result(s, move), 2) == value
        assert stats["nodes"] >= stats["leaves"] > 0 and stats["max_ply"] <= 3


def test_minimax_is_deterministic_and_ties_go_to_the_first_move(positions):
    for s in positions[:10]:
        move, value, stats = minimax(Game(s), s, 4)
        again = minimax(Game(s), s, 4)
        assert (move, value, stats["nodes"]) == (again[0], again[1], again[2]["nodes"])
        assert move == next(m for m, v in stats["root_values"] if v == value)


def test_the_rival_is_the_minimiser(positions):
    s = positions[0]
    game = Game(s)
    s2 = game.result(s, game.moves(s)[0])
    move, value, stats = minimax(game, s2, 3)
    assert s2.to_move == "rival" and value == min(v for _, v in stats["root_values"])


def test_window_rules(positions):
    for s in positions:
        game = Game(s)
        ours = game.moves(s)
        assert WAIT in ours
        first = game.plan_move(s)
        if first in ours:                                     # the tie order: plan, then WAIT
            assert ours[:2] == [first, WAIT]
        else:
            assert ours[0] == WAIT
        for move in ours:
            nxt = game.result(s, move)
            assert game.in_window(nxt.agent) and nxt.agent != s.rival
        after = game.result(s, WAIT)
        assert (after.agent, after.fuel) == (s.agent, s.fuel)
        for move in game.moves(after):
            nxt = game.result(after, move)
            assert game.in_window(nxt.rival) and nxt.rival != after.agent


def test_bad_arguments(positions):
    with pytest.raises(ValueError):
        Game(positions[0], width=8)
    with pytest.raises(ValueError):
        minimax(Game(positions[0]), positions[0], 0)


def test_delivery_bonus_and_delay_penalty(hand):
    state, _ = hand["deliver now"]
    plain, game = Game(state, delivery_bonus=0, delay_penalty=0), Game(state)
    now = game.result(state, "S")                             # delivers on our first move
    assert game.is_terminal(now) == (True, "target delivered") and not is_terminal(now)[0]
    assert game.evaluate(now) == pytest.approx(plain.evaluate(now) + DELIVERY_BONUS)
    # the same delivery one move later is worth DELIVERY_DELAY_PENALTY less
    later = game.result(game.result(game.result(state, WAIT), WAIT), "S")
    assert game.evaluate(later) == pytest.approx(
        plain.evaluate(later) + DELIVERY_BONUS - DELIVERY_DELAY_PENALTY)
    # no bonus without a delivery
    other = game.result(state, "E")
    assert game.evaluate(other) == plain.evaluate(other)


def test_without_the_bonus_the_search_postpones_the_delivery(hand):
    """Why the bonus exists: the evaluation drops when the target switches."""
    state, _ = hand["deliver now"]
    game = Game(state, delivery_bonus=0, delay_penalty=0)
    assert minimax(game, state, 3)[0] == "E"
    assert minimax(Game(state), state, 3)[0] == "S"


@pytest.mark.parametrize("depth", range(2, 7))
@pytest.mark.parametrize("algorithm", ["minimax", "alphabeta"])
def test_hand_made_positions(hand, algorithm, depth):
    for name, (state, correct) in hand.items():
        if depth >= FIRST_CORRECT_DEPTH[name]:
            assert choose_move(state, depth, algorithm=algorithm)[0] in correct, name


def test_effective_branching_factor():
    assert effective_branching_factor(1 + 3 + 9 + 27, 3) == pytest.approx(3.0)
    assert effective_branching_factor(3, 3) == 1.0
    assert math.isfinite(effective_branching_factor(8070, 6))
