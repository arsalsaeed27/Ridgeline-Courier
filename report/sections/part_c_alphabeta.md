_Laiba Rehman (505099) | M. Arsal Saeed (506676) | Ali Salman Mustafa (534732) | M. Rayyan (534733) | instance 38bfda97_

# Part C: Alpha-Beta with our move ordering

## Alpha-Beta
Alpha is the value MAX can already force, beta the value MIN can already force. When alpha ≥ beta, the remaining moves of that position cannot change the result and are skipped (a cutoff). The value is exactly Minimax's.

**Same move as Minimax.** Equal root moves are decided by the game order (plan's next move, WAIT, N, E, S, W, TUNNEL), whatever order they are searched in. For a move that is earlier in the game order than the current best, the root window is opened by one floating-point step below the best value, so a tie is reported exactly. Tests confirm the same value and the same move for every variant. At depth 6 this costs about 5% more nodes (407 vs 389 for static+killer).

## Ordering layers (`oel/game/ordering.py`)
| Variant | What is tried first | Why it should help on our map |
|---|---|---|
| none | N, S, E, W, TUNNEL, WAIT | baseline |
| static | our moves that get closer to the target (true move distance), fuel moves first when fuel is low, WAIT last; rival moves towards our path | walls make Manhattan distance misleading; a blocker hurts by standing on our route |
| static+killer | + 2 moves per ply that caused cutoffs | sibling positions differ by a cell or two |
| ours | + iterative deepening: previous best move first | a shallower search has already seen the rival's answers |
| ours+table | + transposition table (not ordering: reuses values) | on a grid, different move orders reach the same position |

## Results (50 positions; `results/tables/alphabeta_nodes`, `figures/alphabeta_nodes.png`)
Mean nodes, and % saved against Minimax:

| Search | d=2 | d=3 | d=4 | d=5 | d=6 |
|---|---|---|---|---|---|
| Minimax | 16.3 | 62.3 | 224.3 | 874.5 | 3,255.9 |
| none | 13.5 (17%) | 42.8 (31%) | 110.7 (51%) | 314.0 (64%) | 800.3 (75%) |
| static | 12.6 (22%) | 35.3 (43%) | 88.6 (61%) | 205.1 (77%) | 447.0 (86%) |
| static+killer (default) | 12.6 (22%) | 35.3 (43%) | 85.5 (62%) | 195.4 (78%) | 407.4 (88%) |
| ours | 15.5 (5%) | 46.8 (25%) | 105.6 (53%) | 248.3 (72%) | 484.6 (85%) |
| ours+table | 15.5 (5%) | 46.8 (25%) | 102.2 (54%) | 222.7 (75%) | 395.0 (88%) |
| theoretical best | 10.2 | 25.5 | 49.0 | 108.7 | 200.1 |

At depth 6:

| Search | Effective branching | First-move cutoff rate | 95% CI of mean nodes |
|---|---|---|---|
| Minimax | 3.54 | – | 2,750–3,798 |
| none | 2.77 | 47% | 680–930 |
| static | 2.50 | 92% | 389–509 |
| static+killer | 2.47 | 89% | 361–457 |
| ours | 2.57 | 96% | 452–518 |
| ours+table | 2.48 | 95% | 370–421 |

Times are in the tables. They depend on the machine, so compare nodes.

- **Static ordering is the big win:** 44% fewer nodes than no ordering at depth 6.
- **Killer moves add a little:** 9% fewer than static at depth 6, nothing at depths 2–3.
- **Iterative deepening does not pay for itself here.** "ours" visits 19% *more* nodes than static+killer at depth 6. Its last iteration is much better (236 nodes), but the five shallower searches add another 248.
- **The transposition table** (separate row) saves 18% against "ours" at depth 6 and nothing at depths 2–3.

The default game search is **static+killer** (changed in session 3 for this reason); "ours" stays as a reported variant. On node count static+killer is better than "ours", and the table variant is best at depth 6. Iterative deepening would matter with a time limit per move (a usable move after every iteration), which we have not implemented or measured.

**Never more nodes than Minimax?** True for every position without iterative deepening, and for the last iteration with it. The total over all iterations exceeds Minimax in some tiny trees: 21/50 positions at depth 2, 6/50 at depth 3, 2/50 at depths 4–6.

## Why not the theoretical best?
The formula b^⌈d/2⌉ + b^⌊d/2⌋ − 1 (leaves, summed here over all levels) assumes a uniform tree and perfect ordering. We measured each step from it to our search (`results/tables/alphabeta_gap`, depth 6):

| Search | Mean nodes | × formula |
|---|---|---|
| formula | 200.1 | 1.00 |
| perfect (oracle) ordering on our real trees | 215.1 | 1.08 |
| ours, last iteration only | 236.3 | 1.18 |
| static+killer without the root tie rule | 388.8 | 1.94 |
| static+killer | 407.4 | 2.04 |
| ours+table, all iterations | 395.0 | 1.97 |
| ours, all iterations | 484.6 | 2.42 |

1. **The tree shape explains little (8%).** Our trees are not uniform (walls, 2–5 moves per position, early endings).
2. **Our ordering is close to perfect once iterative deepening has run:** the last iteration is within 10% of the oracle.
3. **For "ours", most of the gap is the price of the earlier iterations** (248 of 485 nodes).
4. **Without iterative deepening the gap is ordering mistakes:** static+killer needs 1.9× the oracle. A first-move cutoff rate of 89% still leaves misses, and a miss near the root wastes a whole subtree.
5. **Ties and plateaus are a minor factor.** Only 11% of inner nodes have two or more equal best moves, and a cutoff happens at alpha ≥ beta, so an equal move cuts as well as a better one. The root tie rule, which does depend on ties, costs 5%.

We expected plateaus (equal-valued detours, WAIT) to be the main cause. The measurements do not support that.

## Where ordering helped most and least (`results/tables/alphabeta_by_position`, depth 6)
| Search | Rival on or next to our path (26) | Rival 2+ cells off it (24) |
|---|---|---|
| Minimax | 3,466 | 3,028 |
| none | 922 | 668 |
| static | 473 (49% below none) | 419 (37% below none) |
| static+killer | 439 | 373 |
| ours | 470 | 500 |
| ours+table | 386 | 405 |

- **Most:** with the rival on our path. Unordered search does worst there, and static ordering nearly halves it: which moves matter is clear (go round, or block).
- **Least:** with the rival off our path, where unordered search already prunes more and static ordering has less to add. Iterative deepening hurts most there (500 vs 373 for static+killer).
- Depth 2 is too shallow for ordering to matter much.
- Every saved position has the rival within 4 cells, so these results say nothing about a distant rival. The groups are small (24 and 26).
