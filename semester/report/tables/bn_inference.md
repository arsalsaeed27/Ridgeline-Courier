Laiba Rehman (505099) | M. Arsal Saeed (506676) | Ali Salman Mustafa (534732) | M. Rayyan (534733) | instance 38bfda97

Rejection sampling from the counted tables, seed 10414968055686688206. Exact values from pgmpy VariableElimination on the same model.

| query | P(target=yes given evidence) | exact | estimate n=1,000 | kept | abs error | estimate n=100,000 | kept | abs error |
|---|---|---|---|---|---|---|---|---|
| Q1 | delay given weather=yes, rush_hour=yes | 0.3936 | 0.3543 | 127 | 0.0392 | 0.4011 | 12049 | 0.0075 |
| Q2 | congestion given delay=yes | 0.7005 | 0.7702 | 235 | 0.0697 | 0.7005 | 22863 | 0.0000 |
| Q2 + vehicle_condition=yes | congestion given delay=yes, vehicle_condition=yes | 0.5899 | 0.6667 | 93 | 0.0768 | 0.5860 | 8289 | 0.0040 |
| Q3 | delay given congestion=no, vehicle_condition=yes, driver_fatigue=no | 0.1920 | 0.2114 | 123 | 0.0194 | 0.1960 | 13083 | 0.0040 |

Laiba Rehman (505099) | M. Arsal Saeed (506676) | Ali Salman Mustafa (534732) | M. Rayyan (534733) | instance 38bfda97
