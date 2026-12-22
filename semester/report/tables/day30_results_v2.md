Laiba Rehman (505099) | M. Arsal Saeed (506676) | Ali Salman Mustafa (534732) | M. Rayyan (534733) | instance 38bfda97

30 simulated days, paired by day (same seed for C0, C1 and C2). Frozen model (see definitions.md, Frozen model section). Interval: mean +/- t x s / sqrt(n), n = 30, t = 2.045 (29 df), s = sample standard deviation (n - 1).

| config | metric | mean | sample sd | 95% CI |
|---|---|---|---|---|
| C0 | on_time | 3.93 | 0.58 | [3.72, 4.15] |
| C0 | plain_route_cost | 1530.23 | 175.73 | [1464.62, 1595.84] |
| C0 | interceptions | 6.10 | 1.56 | [5.52, 6.68] |
| C1 | on_time | 3.83 | 0.83 | [3.52, 4.14] |
| C1 | plain_route_cost | 1865.77 | 285.14 | [1759.30, 1972.23] |
| C1 | interceptions | 6.63 | 1.59 | [6.04, 7.23] |
| C2 | on_time | 3.93 | 0.94 | [3.58, 4.29] |
| C2 | plain_route_cost | 1857.67 | 262.60 | [1759.62, 1955.71] |
| C2 | interceptions | 6.90 | 1.58 | [6.31, 7.49] |

Paired differences (same day):

| difference | metric | mean | 95% CI | excludes zero |
|---|---|---|---|---|
| C1 - C0 | on_time | -0.10 | [-0.47, 0.27] | no |
| C1 - C0 | plain_route_cost | 335.53 | [208.98, 462.09] | yes |
| C1 - C0 | interceptions | 0.53 | [-0.35, 1.42] | no |
| C2 - C1 | on_time | 0.10 | [-0.22, 0.42] | no |
| C2 - C1 | plain_route_cost | -8.10 | [-53.12, 36.92] | no |
| C2 - C1 | interceptions | 0.27 | [-0.10, 0.63] | no |

Days with any reschedule failure:

- C0: 0 of 30 days
- C1: 30 of 30 days
- C2: 30 of 30 days

Total run time: 50.0 min with 4 workers.

Laiba Rehman (505099) | M. Arsal Saeed (506676) | Ali Salman Mustafa (534732) | M. Rayyan (534733) | instance 38bfda97
