"""Part C: Alpha-Beta and move ordering, checked against Minimax on the saved positions."""
import pytest

from oel.config import parse_cli
from oel.game import positions as P
from oel.game.minimax import alphabeta, choose_move, minimax
from oel.game.ordering import VARIANTS, Ordering
from oel.game.window import WAIT, Game

DEPTHS = (2, 3, 4, 5)


@pytest.fixture(scope="module")
def positions():
    cfg = parse_cli([])
    return P.sampled_positions(cfg, 50) + [state for _n, state, _c, _w in P.hand_made_positions(cfg)]


@pytest.fixture(scope="module")
def results(positions):
    """{depth: (minimax results, {variant: alpha-beta results})} for every position."""
    out = {}
    for depth in DEPTHS:
        base = [minimax(Game(s), s, depth) for s in positions]
        out[depth] = base, {v: [alphabeta(Game(s), s, depth, ordering=v) for s in positions] for v in VARIANTS}
    return out


@pytest.mark.parametrize("variant", list(VARIANTS))
@pytest.mark.parametrize("depth", DEPTHS)
def test_same_value_and_same_move_as_minimax(results, depth, variant):
    base, variants = results[depth]
    for (move, value, stats), (move2, value2, _) in zip(base, variants[variant]):
        assert value2 == value                                    # ordering never changes the value
        assert dict(stats["root_values"])[move2] == value         # the move really has that value
        assert move2 == move                                      # and the tie rule picks the same one


@pytest.mark.parametrize("depth", DEPTHS)
def test_never_more_nodes_than_minimax(results, depth):
    base, variants = results[depth]
    for name, rows in variants.items():
        iterative = VARIANTS[name].get("iterative", False)
        for (_, _, stats), (_, _, ab) in zip(base, rows):
            # one search to the full depth never visits more than Minimax, in every position
            assert ab["final_nodes"] <= stats["nodes"]
            if not iterative:
                assert ab["nodes"] == ab["final_nodes"]
        # iterative deepening also pays for the shallower searches, which can exceed Minimax in a
        # tiny tree; over the whole set it must still be cheaper from depth 4
        if iterative and depth >= 4:
            assert sum(r[2]["nodes"] for r in rows) < sum(r[2]["nodes"] for r in base)


def test_cutoff_counters(results):
    _, variants = results[5]
    for rows in variants.values():
        for _, _, stats in rows:
            assert 0 <= stats["first_move_cutoffs"] <= stats["cutoffs"] <= stats["nodes"]
    rate = {name: sum(r[2]["first_move_cutoffs"] for r in rows) / sum(r[2]["cutoffs"] for r in rows)
            for name, rows in variants.items()}
    assert rate["static"] > rate["none"]


def test_the_rival_can_be_at_the_root(positions):
    for s in positions[:10]:
        game = Game(s)
        s2 = game.result(s, game.moves(s)[0])
        for variant in VARIANTS:
            assert alphabeta(game, s2, 4, ordering=variant)[:2] == minimax(game, s2, 4)[:2]


def test_orderings_are_permutations_and_wait_is_last(positions):
    for s in positions[:20]:
        game = Game(s)
        for flags in VARIANTS.values():
            assert sorted(Ordering(game, **flags).order(s, game.moves(s), 0)) == sorted(game.moves(s))
        assert Ordering(game, static=True).order(s, game.moves(s), 0)[-1] == WAIT


def test_killer_and_best_move_go_first(positions):
    s = positions[0]
    game = Game(s)
    order = Ordering(game, static=True, killer=True, iterative=True)
    order.record_cutoff(WAIT, 0)
    assert order.order(s, game.moves(s), 0)[0] == WAIT
    best = next(m for m in game.moves(s) if m != WAIT)
    order.record_best(s, best)
    assert order.order(s, game.moves(s), 0)[:2] == [best, WAIT]


def test_choose_move_defaults_to_alphabeta_static_killer(positions):
    _, _, stats = choose_move(positions[0], 4)
    assert (stats["algorithm"], stats["ordering"]) == ("alphabeta", "static+killer")


def test_choose_move_passes_the_delivery_constants_on():
    cfg = parse_cli([])
    state = P.hand_made_positions(cfg)[0][1]                    # "deliver now"
    assert choose_move(state, 3)[0] == "S"
    assert choose_move(state, 3, delivery_bonus=0.0, delay_penalty=0.0)[0] == "E"
