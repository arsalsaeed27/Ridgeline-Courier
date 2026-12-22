Laiba Rehman (505099) | M. Arsal Saeed (506676) | Ali Salman Mustafa (534732) | M. Rayyan (534733) | instance 38bfda97

Day 1 (same seed). Planned = CSP route time (planner costs, the CSP's model). Driving = nominal planner step costs; slip overhead = extra cost on slipped moves; waiting = time held at a pickup until its slot starts. Blocked waits are 1 unit each.

## C1: per vehicle

| vehicle | parcels | planned route time | driving | waiting | slip overhead | blocked waits | clock at end | planned minus (driving + waiting + slips) |
|---|---|---|---|---|---|---|---|---|
| 0 | 6 | 705 | 717 | 0 | 86 | 0 | 803 | -98 |
| 1 | 6 | 734 | 110 | 100 | -10 | 0 | 200 | 534 |
| 2 | 6 | 786 | 687 | 65 | 48 | 0 | 800 | -14 |
| 3 | 6 | 777 | 650 | 121 | 30 | 2 | 803 | -24 |
| 4 | 7 | 778 | 473 | 300 | 34 | 0 | 807 | -29 |

## C2: per vehicle

| vehicle | parcels | planned route time | driving | waiting | slip overhead | blocked waits | clock at end | planned minus (driving + waiting + slips) |
|---|---|---|---|---|---|---|---|---|
| 0 | 6 | 705 | 726 | 0 | 76 | -0 | 802 | -97 |
| 1 | 6 | 734 | 110 | 100 | -10 | -0 | 200 | 534 |
| 2 | 6 | 786 | 662 | 63 | 76 | -0 | 801 | -15 |
| 3 | 6 | 777 | 659 | 113 | 28 | -0 | 800 | -23 |
| 4 | 7 | 778 | 444 | 300 | 58 | -0 | 802 | -24 |

## Parcels whose window had closed before the reschedule (C1)

| parcel | window | vehicle | scheduled slot | picked up in slot | dropped in slot | reschedule slot |
|---|---|---|---|---|---|---|
| 8 | [0, 3] | 0 | 2 | never | never | 2 |
| 16 | [0, 3] | 2 | 2 | never | never | 2 |
| 22 | [0, 3] | 3 | 1 | never | never | 2 |
| 27 | [1, 4] | 4 | 3 | never | never | 2 |
| 32 | [1, 4] | 3 | 1 | never | never | 2 |
| 41 | [1, 4] | 4 | 3 | never | never | 2 |

## Parcels lost at the horizon (C1)

| parcel | vehicle | vehicle clock at end | cells left on its current planned leg | queued legs left |
|---|---|---|---|---|
| 12 | 1 | 200 | 7 | 0 |
| 24 | 3 | 803 | 20 | 2 |
| 28 | 4 | 807 | 0 | 3 |
| 33 | 3 | 803 | 20 | 2 |
| 37 | 1 | 200 | 7 | 0 |
| 39 | 4 | 807 | 0 | 3 |

Reschedule times (slot of the earliest active vehicle): [2, 4, 6]; events fired at (slot, vehicle clock): [(2, 200.0), (4, 401.0), (6, 600.0)]

## Four-column results, plain route cost (day 1)

| config | on time | late | unserved | plain route cost | consistency (on time + late + unserved = 43) |
|---|---|---|---|---|---|
| C0 | 5 | 2 | 36 | 2188.0 | PASS |
| C1 | 7 | 4 | 32 | 2621.0 | PASS |
| C2 | 5 | 6 | 32 | 2603.0 | PASS |

Laiba Rehman (505099) | M. Arsal Saeed (506676) | Ali Salman Mustafa (534732) | M. Rayyan (534733) | instance 38bfda97
