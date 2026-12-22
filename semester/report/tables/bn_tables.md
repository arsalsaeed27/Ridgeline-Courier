Laiba Rehman (505099) | M. Arsal Saeed (506676) | Ali Salman Mustafa (534732) | M. Rayyan (534733) | instance 38bfda97

Counted over 2000 samples (seed from h[0:16] of the '|bn' key; Laplace smoothing, pseudo-count 1). Rows are parent configurations; each row sums to 1.

### weather (no parents)

| n | P(no) | P(yes) |
|---|---|---|
| 2000 | 0.6893 | 0.3107 |

### rush_hour (no parents)

| n | P(no) | P(yes) |
|---|---|---|
| 2000 | 0.6139 | 0.3861 |

### vehicle_condition (no parents)

| n | P(no) | P(yes) |
|---|---|---|
| 2000 | 0.7498 | 0.2502 |

### driver_fatigue (no parents)

| n | P(no) | P(yes) |
|---|---|---|
| 2000 | 0.8067 | 0.1933 |

### congestion (parents: weather, rush_hour)

| weather | rush_hour | n | P(no) | P(yes) |
|---|---|---|---|---|
| 0 | 0 | 840 | 0.9062 | 0.0938 |
| 0 | 1 | 539 | 0.4935 | 0.5065 |
| 1 | 0 | 388 | 0.6103 | 0.3897 |
| 1 | 1 | 233 | 0.1915 | 0.8085 |

### delay (parents: congestion, vehicle_condition, driver_fatigue)

| congestion | vehicle_condition | driver_fatigue | n | P(no) | P(yes) |
|---|---|---|---|---|---|
| 0 | 0 | 0 | 814 | 0.9498 | 0.0502 |
| 0 | 0 | 1 | 167 | 0.8462 | 0.1538 |
| 0 | 1 | 0 | 248 | 0.8080 | 0.1920 |
| 0 | 1 | 1 | 80 | 0.7317 | 0.2683 |
| 1 | 0 | 0 | 421 | 0.5887 | 0.4113 |
| 1 | 0 | 1 | 98 | 0.5000 | 0.5000 |
| 1 | 1 | 0 | 131 | 0.4586 | 0.5414 |
| 1 | 1 | 1 | 41 | 0.3488 | 0.6512 |

Laiba Rehman (505099) | M. Arsal Saeed (506676) | Ali Salman Mustafa (534732) | M. Rayyan (534733) | instance 38bfda97
