_Laiba Rehman (505099) | M. Arsal Saeed (506676) | Ali Salman Mustafa (534732) | M. Rayyan (534733) | instance 38bfda97_

# Part C: the tournament against the patient blocker

## Setup
Three agents play 100 seeded games each against the **patient blocker** (the Alpha-Beta blocker plus the pre-registered patience rule, K = 5), at slip 0.25. Seeds are BASE_SEED + 5000 + i, disjoint from the tuning seeds (BASE_SEED + 1000 + i). Intervals are 95% Wilson intervals.

- (a) plain replanner: our A* plan with rejoin, wait and full replan; no game search, no deadlock rule.
- (b) game search, default evaluation weights.
- (c) game search, tuned weights (see below).

## Results (`results/tables/tournament_main`)

| Agent | Win | Draw | Loss | Mean deliveries (of 5 stops per game) |
|---|---|---|---|---|
| (a) plain replanner | 0 / 100 [0, 4] | 48 [38, 58] | 52 [42, 62] | 1.68 |
| (b) game search, default weights | 0 / 100 [0, 4] | 48 [38, 58] | 52 [42, 62] | 1.53 |
| (c) game search, tuned weights | 0 / 100 [0, 4] | 62 [52, 71] | 38 [29, 48] | 1.68 |

Brackets give the 95% Wilson interval in percent. **Mean deliveries** is the average number of the 5 delivery stops reached per game (out of 5).

**Finding: no tested agent wins against the patient blocker.** The win rate of every agent is below 4% with 95% confidence.

## Non-wins (`results/tables/tournament_nonwins`)
Every game that was not won is classified by the rules in `oel/experiments/games.py`:
- **Deadlock (waiting):** we wait while the rival blocks the route, most often with a slip just beforehand.
- **Stranded:** no legal move left (empty tank, away from a station); often after overrides and detours.
- **Fuel or detour loop:** the last 100 steps stay within 30 cells without waiting (e.g. (a) 48 games).
- **Other:** anything else (e.g. slip into a dead end, step limit).

## Tuned weights (agent c)
The tuned weights come from a one-parameter-at-a-time sensitivity, **chosen by a pre-written rule on 20 games with zero wins in every setting**, not an optimisation. The rule was written before the tuning run and uses tuning seeds only: for each of the eight parameters (six evaluation weights, the delivery bonus and the delivery delay penalty) the level 0.5x, 1x or 2x with the best points is kept; ties go to the higher mean deliveries, then to 1x. The result changes only race (×2) and mobility (×0.5). Because no setting won any game, the differences are one or two games out of 20 and carry no real signal. The tuned weights are saved in `results/tables/tuned_weights.json`, and the sensitivity table in `results/tables/tuning_sensitivity`.

## (c) against (b): suggestive, not significant
Agent (c) drew 62 games to (b)'s 48 and lost 38 to 52. The intervals for the losses overlap (42–62% against 29–48%), so this is **suggestive, not significant**. Both agents win 0 of 100. We would not present (c) as an improvement.

## Replay figure
There was no win in any row, so the replay figure (`results/figures/tournament_replay_nonwin`) shows the non-win game with the most deliveries (a loss, the rival blocks the route at step 305). A win replay will need a winning game to exist.

## Fallbacks
The patience rule could not be met on **1 of 5,609 forced rule turns** across the tournament (the walk fix removed the earlier 223 fallbacks). Each one used the normal blocker move, as the pre-registration says.

## Limitations
- The secondary table against the unconstrained blocker (`results/tables/tournament_main`, full mode only) is not discussed in this section yet.
- Results depend on one instance, one rival depth and our evaluation; they are a finding about this setup, not a general claim about blockers.
- The patience rule is our addition. It is pre-registered and reported, but the unconstrained blocker also never lets us win in the session-3 runs.
