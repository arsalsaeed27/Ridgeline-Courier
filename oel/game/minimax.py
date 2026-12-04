"""Part C: Minimax and Alpha-Beta for the window game (Turn 3), written from scratch.

    move, value, stats = minimax(game, state, depth)
    move, value, stats = alphabeta(game, state, depth, ordering="ours")
    move, value, stats = choose_move(state, depth)      # shared entry point (default: Alpha-Beta)

How Minimax works here:
  - MAX (our agent) picks the move with the HIGHEST value, MIN (the rival) the LOWEST.
  - The value of a position is: evaluate() if the game is over there or no depth is left;
    otherwise the max (our turn) or min (rival's turn) of the values after each legal move.
  - So Minimax assumes the rival always answers with the move that is worst for us, and
    picks the move whose worst case is best.
Depth is in PLIES: depth 1 = one move by the player to move, then evaluate.

How Alpha-Beta works: the same search, but it stops looking at a position's remaining moves once
they can no longer change the result.
  - alpha = the value MAX can already force somewhere above; beta = the value MIN can already force.
  - As soon as alpha >= beta at a node, one of the players higher up would never let the game get
    here: skip the other moves (a CUTOFF). The root value is exactly Minimax's.

Determinism and ties: the "game order" of moves is game.moves() (ours: the plan's next move, then
WAIT, then N, E, S, W, TUNNEL; the rival: N, E, S, W, WAIT). Among equally good root moves the one
EARLIEST in the game order wins. Minimax gets this by replacing the best move only if STRICTLY
better. Alpha-Beta may SEARCH the root moves in another order, so for a move that comes earlier in
the game order than the current best it opens the window by the smallest possible amount (the next
float below the best value): a tie is then reported exactly, and Alpha-Beta returns the same MOVE
as Minimax, not just the same value.

stats: nodes (every position visited, the root included), leaves (positions scored with
evaluate()), terminal_leaves (of which the game was over), max_ply (deepest ply reached),
time_s, root_values. Alpha-Beta adds: cutoffs, first_move_cutoffs (cutoffs caused by the first
move tried: a measure of ordering quality), final_nodes (nodes of the last iteration; with
iterative deepening `nodes` counts ALL iterations), table_hits. In Alpha-Beta's root_values only
the best move's value is exact; the others may be bounds.
"""
from __future__ import annotations

import math
import time

from oel.game.ordering import VARIANTS, Ordering
from oel.game.window import DEFAULT_WIDTH, DELIVERY_BONUS, DELIVERY_DELAY_PENALTY, Game

DEFAULT_ALGORITHM = "alphabeta"
DEFAULT_ORDERING = "static+killer"    # cheapest without a table (alphabeta_nodes)
EXACT, LOWER, UPPER = 0, 1, 2          # what a transposition-table value means


def minimax(game: Game, state, depth: int):
    """Returns (best move, its value, stats). The root may be our turn (MAX) or the rival's (MIN)."""
    if depth < 1:
        raise ValueError("depth must be at least 1 ply")
    stats = {"nodes": 0, "leaves": 0, "terminal_leaves": 0, "max_ply": 0}

    def value(s, depth_left: int, ply: int) -> float:
        stats["nodes"] += 1
        stats["max_ply"] = max(stats["max_ply"], ply)
        over = game.is_terminal(s)[0]
        if over or depth_left == 0:
            stats["leaves"] += 1
            stats["terminal_leaves"] += over
            return game.evaluate(s)
        if s.to_move == "agent":                       # MAX: the best for us
            best = -math.inf
            for move in game.moves(s):
                best = max(best, value(game.result(s, move), depth_left - 1, ply + 1))
            return best
        best = math.inf                                # MIN: the worst for us
        for move in game.moves(s):
            best = min(best, value(game.result(s, move), depth_left - 1, ply + 1))
        return best

    t0 = time.perf_counter()
    stats["nodes"] += 1                                # the root
    maximising = state.to_move == "agent"
    best_move, best_value = None, -math.inf if maximising else math.inf
    root_values = []
    for move in game.moves(state):
        v = value(game.result(state, move), depth - 1, 1)
        root_values.append((move, v))
        if (maximising and v > best_value) or (not maximising and v < best_value):   # strictly better
            best_move, best_value = move, v
    stats["time_s"] = time.perf_counter() - t0
    stats["root_values"] = root_values
    stats["max_ply"] = max(stats["max_ply"], 1)
    return best_move, best_value, stats


def alphabeta(game: Game, state, depth: int, alpha: float = -math.inf, beta: float = math.inf,
              ordering=DEFAULT_ORDERING, exact_ties: bool = True):
    """Returns (best move, its value, stats). `ordering` is a name in ordering.VARIANTS (or an
    Ordering object, used by the gap analysis). With the default (infinite) window the move and
    value equal Minimax's. exact_ties=False switches the root tie rule off (only to measure what
    it costs: the value stays right, but a tied move may then differ from Minimax's)."""
    if depth < 1:
        raise ValueError("depth must be at least 1 ply")
    order = ordering if isinstance(ordering, Ordering) else Ordering(game, **VARIANTS[ordering])
    stats = {"nodes": 0, "leaves": 0, "terminal_leaves": 0, "max_ply": 0, "cutoffs": 0,
             "first_move_cutoffs": 0, "table_hits": 0}
    table = {}           # (state, depth left) -> (value, EXACT / LOWER / UPPER)

    def cutoff(move, ply: int, index: int) -> None:
        stats["cutoffs"] += 1
        stats["first_move_cutoffs"] += index == 0
        order.record_cutoff(move, ply)

    def search(s, depth_left: int, ply: int, alpha: float, beta: float) -> float:
        stats["nodes"] += 1
        stats["max_ply"] = max(stats["max_ply"], ply)
        over = game.is_terminal(s)[0]
        if over or depth_left == 0:
            stats["leaves"] += 1
            stats["terminal_leaves"] += over
            return game.evaluate(s)

        if order.table and (s, depth_left) in table:     # same position, same remaining depth
            stored, kind = table[(s, depth_left)]
            if kind == EXACT or (kind == LOWER and stored >= beta) or (kind == UPPER and stored <= alpha):
                stats["table_hits"] += 1
                return stored

        alpha_in, beta_in = alpha, beta                  # the window as it was on entry
        maximising = s.to_move == "agent"
        best, best_move = -math.inf if maximising else math.inf, None
        for index, move in enumerate(order.order(s, game.moves(s), ply)):
            v = search(game.result(s, move), depth_left - 1, ply + 1, alpha, beta)
            if maximising:
                if v > best:
                    best, best_move = v, move
                alpha = max(alpha, best)
            else:
                if v < best:
                    best, best_move = v, move
                beta = min(beta, best)
            if alpha >= beta:                             # the rest can't change anything above
                cutoff(move, ply, index)
                break
        order.record_best(s, best_move)
        if order.table:
            # outside the entry window the value is only a bound on the true value
            kind = UPPER if best <= alpha_in else LOWER if best >= beta_in else EXACT
            table[(s, depth_left)] = (best, kind)
        return best

    def root(d: int):
        """One full search to depth d, with the tie rule of the module docstring."""
        stats["nodes"] += 1
        maximising = state.to_move == "agent"
        moves = game.moves(state)
        rank = {move: i for i, move in enumerate(moves)}          # the game order decides ties
        best_move, best_value = None, -math.inf if maximising else math.inf
        values = []
        for index, move in enumerate(order.order(state, moves, 0)):
            a, b = alpha, beta
            if best_move is not None:
                earlier = exact_ties and rank[move] < rank[best_move]
                if maximising:     # an earlier move must also be able to report a TIE
                    a = max(alpha, math.nextafter(best_value, -math.inf) if earlier else best_value)
                else:
                    b = min(beta, math.nextafter(best_value, math.inf) if earlier else best_value)
            v = search(game.result(state, move), d - 1, 1, a, b)
            values.append((move, v))
            better = v > best_value if maximising else v < best_value
            if best_move is None or better or (v == best_value and rank[move] < rank[best_move]):
                best_move, best_value = move, v
            if (maximising and best_value >= beta) or (not maximising and best_value <= alpha):
                cutoff(move, 0, index)                    # only with a finite window from the caller
                break
        order.record_best(state, best_move)
        return best_move, best_value, values

    t0 = time.perf_counter()
    depths = range(1, depth + 1) if order.iterative else (depth,)
    for d in depths:                                      # iterative deepening: shallow first
        before = stats["nodes"]
        best_move, best_value, root_values = root(d)
        stats["final_nodes"] = stats["nodes"] - before
    stats["time_s"] = time.perf_counter() - t0
    stats["root_values"] = root_values
    stats["max_ply"] = max(stats["max_ply"], 1)
    return best_move, best_value, stats


# the shared entry point: both algorithms run on identical positions
ALGORITHMS = {"minimax": minimax, "alphabeta": alphabeta}


def choose_move(state, depth: int, algorithm: str = DEFAULT_ALGORITHM, width: int = DEFAULT_WIDTH,
                weights: dict | None = None, ordering: str = DEFAULT_ORDERING,
                delivery_bonus: float = DELIVERY_BONUS, delay_penalty: float = DELIVERY_DELAY_PENALTY):
    """Build the window game around `state` and search it. Returns (move, value, stats).
    Default: Alpha-Beta with the "static+killer" ordering. `ordering` is ignored by Minimax.
    delivery_bonus / delay_penalty: the window game's two constants (tuned in session 4)."""
    game = Game(state, width=width, weights=weights, delivery_bonus=delivery_bonus,
                delay_penalty=delay_penalty)
    if algorithm == "alphabeta":
        move, value, stats = alphabeta(game, state, depth, ordering=ordering)
        stats["ordering"] = ordering
    else:
        move, value, stats = ALGORITHMS[algorithm](game, state, depth)
    stats["algorithm"] = algorithm
    stats["depth"] = depth
    return move, value, stats


def effective_branching_factor(nodes: int, depth: int) -> float:
    """b* such that a full tree of this depth has `nodes` nodes: 1 + b + b^2 + ... + b^depth = nodes
    (solved by bisection). The standard way to compare search effort across depths."""
    if nodes <= depth + 1:
        return 1.0

    def total(b):
        return sum(b ** i for i in range(depth + 1))

    lo, hi = 1.0, float(nodes)
    for _ in range(100):
        mid = (lo + hi) / 2
        if total(mid) < nodes:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2
