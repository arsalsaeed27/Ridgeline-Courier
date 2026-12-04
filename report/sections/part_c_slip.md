_Laiba Rehman (505099) | M. Arsal Saeed (506676) | Ali Salman Mustafa (534732) | M. Rayyan (534733) | instance 38bfda97_

# Part C: the Alpha-Beta blocker, our decision loop, slips and the cost gap

## The rival (`oel/game/rival.py`)
Each turn it builds the 9×9 window game around our position and picks its move by Alpha-Beta at the instance's depth (6), as the minimiser of our evaluation (zero-sum).

- **Assumption, what it observes:** our position, fuel, delivered parcels and the next 8 cells of our current plan. It cannot foresee slips.
- **Added rule:** the window is centred on us, so a rival outside it could never approach. It then takes one step along a shortest path to our next planned cells.
- Movement rules are the simulator's: one cell per turn, no fuel, never into our cell.
- `none`, `greedy_blocker` (the old placeholder) and `alphabeta_blocker` can be chosen (`--rival`).

## Our decision loop (`oel/game/agent.py`)
It looks at the real state before every step:
1. After 3 waits in a row (**deadlock rule**): replan with the rival's cell as a wall; if that finds nothing, or we stall again before delivering, wall its neighbours too.
2. Rival within 2 cells of us or of our next 3 cells: Alpha-Beta (depth 4) picks the move (**game-search override**).
3. Otherwise follow the A* plan; after a slip rejoin it if within 4 cells, else replan in full.

A *slip* is an intended move replaced by a perpendicular one. A *replan trigger* is a step whose real state differs from the predicted one.

## Slip sweep against the Alpha-Beta blocker
`results/tables/slip_sweep`, 30 seeded games per level, Wilson 95% intervals; `figures/slip_sweep.png`.

| Slip | Win | Draw | Loss | Mean cost, all games | Slips | Waits |
|---|---|---|---|---|---|---|
| 0 | 13% [5, 30] | 87% [70, 95] | 0% [0, 11] | 768 | 0 | 368 |
| 0.1 | 7% [2, 21] | 87% [70, 95] | 7% [2, 21] | 772 | 14 | 408 |
| 0.25 | 0% [0, 11] | 80% [63, 90] | 20% [10, 37] | 699 | 23 | 441 |
| 0.35 | 0% [0, 11] | 67% [49, 81] | 33% [19, 51] | 705 | 37 | 397 |
| 0.5 | 0% [0, 11] | 60% [42, 75] | 40% [25, 58] | 647 | 54 | 346 |

The paired extra cost (same seed at slip 0) needs seeds won at both levels. There are none above slip 0, so it cannot be reported against this rival. Costs of unfinished games are not comparable with finished ones.

**The rival, not the slips, is what stops us:** even with no slips, 26 of 30 games are not won.

## How games that were not won ended
Rules are in `oel/experiments/games.py`; every cause is in `results/tables/slip_causes`. Share of all games:

| Slip | Deadlock (waiting) | Fuel or detour loop | Other | Won but over 1.5× the plan |
|---|---|---|---|---|
| 0 | 67% | 20% | 0% | 10% |
| 0.1 | 77% | 17% | 0% | 7% |
| 0.25 | 87% | 13% | 0% | 0% |
| 0.35 | 80% | 20% | 0% | 0% |
| 0.5 | 70% | 30% | 0% | 0% |

- **Deadlock:** the rival blocks the route and we wait. From slip 0.1 up, many begin just after a slip next to the rival (20–63% of games).
- **Fuel:** at slip 0.5, 27% of games strand after slips waste fuel.
- Replays: `figures/slip_replay_1.png` (blocked at slip 0.5) and `slip_replay_2.png` (stranded after slips).

## What the no-slip assumption gets wrong
A* plans 147 moves that cost 353, with fuel to spare only up to the reserve of 20. With slips and no rival (30 seeds):
- 12 of 30 games strand, although the plan was feasible;
- the 18 finished games cost **721 instead of 353 (+368)**;
- there are on average 63 slips, 18 failed moves and 3.5 extra recharges per game.

At slip 0.5 the agent no longer finishes against the blocker at all. Slips also *break* standoffs (waits fall from 441 to 346), but the fuel they burn turns draws into losses.

## The cost gap, decomposed
Paired runs on the same 30 seeds (`results/tables/cost_gap*`).

| Case | Win / draw / loss | Waits | Failed moves | Cost to first delivery |
|---|---|---|---|---|
| (a) no slip, no rival | 30 / 0 / 0 | 0 | 0 | 14.0 |
| (b) slip only | 18 / 0 / 12 | 0 | 18.4 | 23.8 |
| (c) rival only | 4 / 26 / 0 | 368 | 0 | 57.2 |
| (d) both | 0 / 24 / 6 | 441 | 8.3 | 35.0 |

- **(a) equals the planned cost 353 on all 30 seeds,** so the simulator and the planner agree.
- **No seed is won in all four cases**, so the whole-delivery cost cannot be split four ways.
- **Slip alone, whole delivery** (18 seeds won in (a) and (b)): +368.
- **Cost to the first delivery** (all 30 seeds): slip +9.8, rival +43.2, interaction −32.0, total +21.0. This covers only the first, short leg (14 of 353), so it does not stand for the whole route.

The negative interaction means the effects do not add: a slip can knock us out of a standoff.

## Does anything help? (`results/tables/rival_comparison`, slip 0.25, 30 games each)

| Rival | Agent | Win | Draw | Loss |
|---|---|---|---|---|
| greedy | plain replanner | 30% | 27% | 43% |
| greedy | decision loop, no deadlock rule | 7% | 73% | 20% |
| greedy | decision loop + rule | 30% | 23% | 47% |
| greedy | plain replanner + rule | 33% | 23% | 43% |
| Alpha-Beta | plain replanner | 0% | 100% | 0% |
| Alpha-Beta | decision loop, no rule | 0% | 100% | 0% |
| Alpha-Beta | decision loop + rule | 0% | 80% | 20% |
| Alpha-Beta | plain replanner + rule | 0% | 77% | 23% |

- **Against the Alpha-Beta blocker nothing wins** (0 of 30 in every row).
- **The game-search override does not help.** Without the deadlock rule it is much worse than simply replanning (7% vs 30% against the greedy rival). Our window search often rates waiting as best: the evaluation scores where we end up, and a blocker leaves no better square within 2 of our moves.
- **The deadlock rule** turns some draws into losses: detours cost fuel.
- We did not weaken the rival. A rival that moves at our speed, sees our route and never tires can hold a narrow passage indefinitely. A "limited patience" rival would be a different, separately labelled experiment.

## Fuel reserve and demo, rerun with the blocker
- **Fuel reserve** (30 games each, slip 0.25): **0 wins at every reserve** (0, 5, 10, 15, 20), so the experiment can no longer rank them. We keep 20, which also keeps Part D's cached plans valid.
- **Default demo** (seed 952097431): draw at the 600-step limit, cost 893, 43 slips, 452 waits.
