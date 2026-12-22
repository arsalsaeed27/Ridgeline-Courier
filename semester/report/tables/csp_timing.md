Laiba Rehman (505099) | M. Arsal Saeed (506676) | Ali Salman Mustafa (534732) | M. Rayyan (534733) | instance 38bfda97

| instance | method | solved | effort | start conflicts | final conflicts | runtime (s) |
|---|---|---|---|---|---|---|
| daily | backtracking (MRV + forward checking) | no | 2000 assignments tried, 1190 backtracks (budget reached) | - | - | 9.931 |
| daily | min-conflicts | no | 5000 steps | 40 | 15 | 20.388 |
| stress | backtracking (MRV + forward checking) | no | 2000 assignments tried, 1134 backtracks (budget reached) | - | - | 23.819 |
| stress | min-conflicts | no | 5000 steps | 166 | 77 | 58.356 |

## Labelled scale-up: 64 parcels (our experiment, not part of the instructor's instance)

Seed: h[0:16] of sha256(sorted CMS IDs + '|scaleup64'). Feasibility bound: 2 vehicles x 4 parcels x 8 slots = 64 parcels, so 64 is the largest size the bound allows.

| method | solved | effort | start conflicts | final conflicts | runtime (s) |
|---|---|---|---|---|---|
| backtracking (MRV + forward checking) | no | 2000 assignments tried, 1052 backtracks (budget reached) | - | - | 11.002 |
| min-conflicts | no | 5000 steps | 70 | 28 | 24.677 |
| min-conflicts with restarts (chunks of 5000, seeds 2026+k, step budget 200000, wall cap 120 s) | no | 35000 steps in 7 restarts; no schedule found within budget | - | 24 (best) | 122.6 |

Laiba Rehman (505099) | M. Arsal Saeed (506676) | Ali Salman Mustafa (534732) | M. Rayyan (534733) | instance 38bfda97
