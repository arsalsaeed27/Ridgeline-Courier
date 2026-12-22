Laiba Rehman (505099) | M. Arsal Saeed (506676) | Ali Salman Mustafa (534732) | M. Rayyan (534733) | instance 38bfda97

C1, day 1 (same seed as the day run). Reasons are the simulator's record at the point each parcel was lost.

## Per scheduled parcel

| parcel | vehicle | scheduled slot | window | delivered slot | status | reason |
|---|---|---|---|---|---|---|
| 1 | 1 | 1 | [1, 4] | not delivered | not delivered | vehicle breakdown (carried parcel) |
| 2 | 1 | 6 | [4, 7] | not delivered | not delivered | reschedule: no feasible placement |
| 3 | 3 | 1 | [0, 3] | 3 | on time | - |
| 4 | 1 | 6 | [3, 6] | not delivered | not delivered | reschedule: no feasible placement |
| 5 | 0 | 2 | [2, 5] | not delivered | not delivered | reschedule: no feasible placement |
| 7 | 0 | 0 | [0, 3] | 1 | on time | - |
| 8 | 0 | 2 | [0, 3] | not delivered | not delivered | reschedule: no feasible placement |
| 12 | 1 | 4 | [4, 7] | not delivered | not delivered | reschedule: no feasible placement |
| 15 | 2 | 0 | [0, 3] | 1 | on time | - |
| 16 | 2 | 2 | [0, 3] | not delivered | not delivered | reschedule: no feasible placement |
| 17 | 0 | 5 | [2, 5] | not delivered | not delivered | reschedule: no feasible placement |
| 20 | 4 | 3 | [0, 3] | 5 | delivered late | delivered after window end |
| 21 | 4 | 3 | [2, 5] | not delivered | not delivered | reschedule: no feasible placement |
| 22 | 3 | 1 | [0, 3] | not delivered | not delivered | reschedule: no feasible placement |
| 23 | 0 | 5 | [4, 7] | not delivered | not delivered | reschedule: no feasible placement |
| 24 | 3 | 7 | [4, 7] | not delivered | not delivered | reschedule: no feasible placement |
| 25 | 2 | 2 | [1, 4] | not delivered | not delivered | reschedule: no feasible placement |
| 26 | 0 | 0 | [0, 3] | 3 | on time | - |
| 27 | 4 | 3 | [1, 4] | not delivered | not delivered | reschedule: no feasible placement |
| 28 | 4 | 7 | [4, 7] | not delivered | not delivered | reschedule: no feasible placement |
| 31 | 1 | 1 | [0, 3] | not delivered | not delivered | reschedule: no feasible placement |
| 32 | 3 | 1 | [1, 4] | not delivered | not delivered | reschedule: no feasible placement |
| 33 | 3 | 5 | [2, 5] | not delivered | not delivered | reschedule: no feasible placement |
| 34 | 2 | 4 | [1, 4] | not delivered | not delivered | reschedule: no feasible placement |
| 35 | 3 | 3 | [1, 4] | not delivered | not delivered | reschedule: no feasible placement |
| 36 | 4 | 7 | [4, 7] | not delivered | not delivered | reschedule: no feasible placement |
| 37 | 1 | 4 | [4, 7] | not delivered | not delivered | reschedule: no feasible placement |
| 38 | 2 | 4 | [2, 5] | not delivered | not delivered | reschedule: no feasible placement |
| 39 | 4 | 6 | [4, 7] | not delivered | not delivered | reschedule: no feasible placement |
| 41 | 4 | 3 | [1, 4] | not delivered | not delivered | reschedule: no feasible placement |
| 42 | 2 | 0 | [0, 3] | 2 | on time | - |

## Reason counts (31 scheduled parcels)

| reason | parcels |
|---|---|
| reschedule: no feasible placement | 24 |
| - | 5 |
| vehicle breakdown (carried parcel) | 1 |
| delivered after window end | 1 |

## Per vehicle: planned (CSP model) vs simulated time

| vehicle | parcels | planned route time (CSP) | simulated drive | simulated wait for slots | slip extra cost | simulated clock at end | planned minus (drive + wait) | blocked waits |
|---|---|---|---|---|---|---|---|---|
| 0 | 6 | 705 | 351 | 0 | 36 | 351 | 354 | 0 |
| 1 | 6 | 734 | 100 | 100 | 22 | 200 | 534 | 0 |
| 2 | 6 | 786 | 297 | 0 | 26 | 297 | 489 | 0 |
| 3 | 6 | 777 | 268 | 100 | 40 | 368 | 409 | 0 |
| 4 | 7 | 778 | 233 | 300 | 22 | 533 | 245 | 0 |

Laiba Rehman (505099) | M. Arsal Saeed (506676) | Ali Salman Mustafa (534732) | M. Rayyan (534733) | instance 38bfda97
