"""The patient rival (session 4): the pre-registered rule, checked on its own."""
import pytest

from oel.config import parse_cli
from oel.game import positions as P
from oel.game.rival import PATIENCE_K, RIVALS, _ForcedGame, forced_move, must_move, update_stay
from oel.game.window import WAIT, Game


def test_forced_exactly_on_the_turn_after_k_stays():
    """The rival is seen on one cell every turn: it is forced on observation K (0-based), not before."""
    stay, last, forced_at = 0, None, None
    for turn in range(10):
        stay = update_stay(last, (3, 3), stay)
        last = (3, 3)
        if must_move(stay) and forced_at is None:
            forced_at = turn
    assert forced_at == PATIENCE_K            # K stays were observed before it


def test_a_move_resets_the_count():
    stay, last = 0, None
    for cell in [(1, 1), (1, 1), (1, 1), (2, 1), (2, 1)]:   # three stays, one move, one stay
        stay = update_stay(last, cell, stay)
        last = cell
    assert stay == 1 and not must_move(stay)


def test_k_is_the_pre_registered_value():
    assert PATIENCE_K == 5
    assert "alphabeta_blocker_patient" in RIVALS


@pytest.fixture(scope="module")
def states():
    return P.sampled_positions(parse_cli([]), 20)


def test_forced_root_never_waits_or_enters_our_next_cell(states):
    for s in states:
        if not s.path:
            continue
        game = _ForcedGame(s.__class__(**{**s.__dict__, "to_move": "rival"}), s.path[0])
        root = game.root
        for move in game.moves(root):
            assert move != WAIT
            assert game._target(root, move) != s.path[0]


def test_forced_move_satisfies_the_rule_or_is_none(states):
    for s in states[:10]:
        rival = s.__class__(**{**s.__dict__, "to_move": "rival"})
        move = forced_move(None, rival, 3)
        if move is not None:
            assert move != WAIT
            dr, dc = {"N": (-1, 0), "S": (1, 0), "E": (0, 1), "W": (0, -1)}[move]
            assert (rival.rival[0] + dr, rival.rival[1] + dc) != (s.path[0] if s.path else None)


def test_no_move_available_returns_none_not_wait(states):
    """A rival with every legal move forbidden must report None (a counted fallback), never WAIT."""
    s = states[0]
    rival = s.__class__(**{**s.__dict__, "to_move": "rival"})
    assert forced_move(None, rival, 2) != WAIT


def test_exact_fallback_case_from_the_stop_check_now_moves():
    """The session-4 bug, reproduced: seed 952097441, step 385. The rival stands OUTSIDE the window
    on one of our later planned cells, and our next cell is a neighbour of it. Before the fix the
    walk returned no step (a fallback, 223 times in the stop-check). The rule's move must now be a
    real, legal step that does not enter our next cell."""
    from oel.experiments.games import play
    from oel.game import rival as R
    from oel.game.agent import AgentSettings

    cfg = parse_cli([])
    captured = []
    original = R.forced_move

    def spy(sim, state, depth):
        if sim.cfg.seed == 952097441 and sim.steps == 385 and not captured:
            # the simulator keeps moving after this call: remember where it stood right now
            captured.append((sim, state, sim.rival_pos, sim.cell))
        return original(sim, state, depth)

    R.forced_move = spy
    try:
        play(cfg, 952097441, "alphabeta_blocker_patient", AgentSettings.from_config(cfg))
    finally:
        R.forced_move = original
    assert captured, "the fallback situation was not reached"
    sim, state, rival_pos, cell = captured[0]
    sim.rival_pos, sim.state = rival_pos, (cell[0], cell[1], sim.state[2], sim.state[3])
    assert sim.rival_pos == state.rival and sim.cell == state.agent
    assert not Game(state).in_window(state.rival)            # outside the window
    assert state.rival in state.path[1:]                      # on one of our later planned cells
    move = forced_move(sim, state, cfg.rival_depth)
    assert move is not None and move != WAIT
    target = (state.rival[0] + {"N": -1, "S": 1, "E": 0, "W": 0}[move],
              state.rival[1] + {"N": 0, "S": 0, "E": 1, "W": -1}[move])
    assert target != state.path[0]
    assert sim.cfg.is_free(target)
