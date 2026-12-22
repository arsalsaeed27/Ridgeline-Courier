Laiba Rehman (505099) | M. Arsal Saeed (506676) | Ali Salman Mustafa (534732) | M. Rayyan (534733) | instance 38bfda97

| instance | method | solved | effort | start conflicts | final conflicts | runtime (s) |
|---|---|---|---|---|---|---|
| daily | backtracking (MRV + forward checking) | yes | 43 assignments tried, 0 backtracks | - | - | 0.093 |
| daily | min-conflicts | yes | 80 steps | 18 | 0 | 0.075 |
| stress | backtracking (MRV + forward checking) | no | 2000 assignments tried, 893 backtracks (budget reached) | - | - | 12.373 |
| stress | min-conflicts | no | 5000 steps | 81 | 17 | 21.971 |

## Labelled scale-up: 64 parcels (our experiment, not part of the instructor's instance)

Seed: h[0:16] of sha256(sorted CMS IDs + '|scaleup64'). Feasibility bound: 2 vehicles x 4 parcels x 8 slots = 64 parcels, so 64 is the largest size the bound allows.

| method | solved | effort | start conflicts | final conflicts | runtime (s) |
|---|---|---|---|---|---|
| backtracking (MRV + forward checking) | no | 2000 assignments tried, 1546 backtracks (budget reached) | - | - | 1.498 |
| min-conflicts | no | 5000 steps | 39 | 2 | 6.425 |
| min-conflicts with restarts (chunks of 5000, seeds 2026+k, step budget 200000, wall cap 120 s) | yes | 10435 steps in 3 restarts; found with 0 conflicts | - | 0 (best) | 11.3 |


checker: all PASS
Laiba Rehman (505099) | M. Arsal Saeed (506676) | Ali Salman Mustafa (534732) | M. Rayyan (534733) | instance 38bfda97
