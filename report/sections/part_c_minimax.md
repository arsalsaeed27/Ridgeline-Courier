_Laiba Rehman (505099) | M. Arsal Saeed (506676) | Ali Salman Mustafa (534732) | M. Rayyan (534733) | instance 38bfda97_

# Part C: the window game and Minimax

## What the game is
Searching our robot and the blocker on the whole 40×40 map is far too big, so each decision is a small game in a **9×9 window** centred on our agent (`oel/game/window.py`).

| Rule | Choice | Why |
|---|---|---|
| Players | our agent is MAX, the rival is MIN; they alternate | zero-sum on our evaluation |
| Depth | counted in plies (one move by one player); 6 = 3 moves each | matches the rival's depth limit |
| Window | fixed at the root; outside it is a wall for both | keeps the game small; the evaluation still sees the whole map |
| Our moves | N, E, S, W, TUNNEL (exit inside the window), WAIT; real fuel, terrain, hill rules | same legality as the simulator |
| Rival moves | N, E, S, W, WAIT; no fuel, no terrain cost | how the simulator moves the rival |
| Occupied cells | neither robot enters the other's cell | the blocker acts as a wall |
| End of game | target stop delivered, all delivered, stranded, step limit, or depth limit | |
| Leaf value | `evaluate()` (six features, see part_c_evaluation.md) + the delivery bonus | |

## Minimax
`oel/game/minimax.py`, written from scratch. At our turn it takes the largest value of the children, at the rival's turn the smallest; leaves are scored by the evaluation. It assumes the rival always gives the reply that is worst for us.

## Ties
The best root move is often tied (table below), so the tie rule matters. Among equal moves the first in this order wins: **the plan's next move, then WAIT, then N, E, S, W, TUNNEL**. The evaluation scores where we end up, not what the moves cost, so "wait" and "wander off and come back" can score the same. In the simulator they differ: a wait costs one step and no fuel, a move costs terrain and fuel. So on a tie we follow the plan, and if it is blocked we wait.

Alpha-Beta keeps the identical move, not just the identical value (see part_c_alphabeta.md).

## Delivery bonus
Delivering the target switches the target to the next stop. `race` and `interference` are then measured against a different stop and path and can fall by more than the +2 that `delivered` gains. On the hand-made position "deliver now", Minimax without a fix scored walking round the stop (E, 1.63) above delivering (S, 1.39) at depths 3–6.

Fix, in `window.py` only: a game that ends by delivering the target gets `DELIVERY_BONUS = 5` minus `DELIVERY_DELAY_PENALTY = 0.5` for each extra move of ours. The penalty is needed: with the bonus alone, "deliver later" still beat "deliver now" at depths 5 and 6.

**Effect on the 50 saved positions: no best root move changes at any depth** (`results/tables/delivery_fix_summary`). Only 3 (depth 2) to 5 (depths 5–6) of them have the target close enough to be reached within the search. The saved positions therefore say little about the fix; its evidence is the hand-made position (E before, S after at depths 3–6). Both constants are untuned.

## Test positions
- **50 sampled positions** (`oel/game/positions.json`): taken from seeded simulator runs against the placeholder rival, with the rival inside the window and within 4 cells of our agent or path.
- **3 hand-made positions** with an answer that can be argued without searching: deliver now (S), wait at a blocked corridor (WAIT), go round a blocker at equal length (E). The corridor one is correct only from depth 3: at depth 2 the search cannot see far enough.

## Node counts
`results/tables/minimax_nodes` (mean over 50 positions, 95% bootstrap CI):

| Depth | Mean nodes | 95% CI | Max | Effective branching | Best root move tied |
|---|---|---|---|---|---|
| 2 | 16.3 | 15–18 | 26 | 3.40 | 1/50 (2%) |
| 3 | 62.3 | 57–69 | 114 | 3.51 | 7/50 (14%) |
| 4 | 224.3 | 197–253 | 466 | 3.48 | 9/50 (18%) |
| 5 | 874.5 | 755–1,002 | 2,112 | 3.55 | 18/50 (36%) |
| 6 | 3,255.9 | 2,750–3,798 | 8,070 | 3.54 | 16/50 (32%) |

Each extra ply multiplies the work by about 3.5, which is why pruning is needed.

## Limits
- The blocker is invisible to the game when it is outside the window.
- A tunnel whose exit is outside the window cannot be used.
- The saved positions come from runs against the placeholder rival, not the final Alpha-Beta blocker.
