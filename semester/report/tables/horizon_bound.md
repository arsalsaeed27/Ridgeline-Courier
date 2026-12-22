Laiba Rehman (505099) | M. Arsal Saeed (506676) | Ali Salman Mustafa (534732) | M. Rayyan (534733) | instance 38bfda97

Per-parcel cost = OEL planner cost depot -> origin plus origin -> destination (semester/api.py, fuel reserve 0). Split: greedy (largest first, least-loaded vehicle) then pairwise local swap, objective (max load, sum of squares). Horizon: 5 vehicles x 8 slots x 100 = 4000 units in total, 800 per vehicle.

| quantity | value |
|---|---|
| sum of the 43 per-parcel trips (no sharing) | 6718.0 |
| capacity, all vehicles | 4000 |
| ratio: sum of trips / capacity | 1.679 |
| best split: largest vehicle load | 1344.0 |
| best split: vehicle loads | 1344.0, 1343.0, 1344.0, 1344.0, 1343.0 |
| best split: parcels served within 800 per vehicle | 28 of 43 |
| all 43 fit the best split | no |

Laiba Rehman (505099) | M. Arsal Saeed (506676) | Ali Salman Mustafa (534732) | M. Rayyan (534733) | instance 38bfda97
