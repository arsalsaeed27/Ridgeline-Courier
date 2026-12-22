Laiba Rehman (505099) | M. Arsal Saeed (506676) | Ali Salman Mustafa (534732) | M. Rayyan (534733) | instance 38bfda97

30 simulated days, paired by day (same seed for C0, C1 and C2). Frozen model (see definitions.md, Frozen model section). Interval: mean +/- t x s / sqrt(n), n = 30, t = 2.045 (29 df), s = sample standard deviation (n - 1).

| config | metric | mean | sample sd | 95% CI |
|---|---|---|---|---|
| C0 | on_time | 5.27 | 0.45 | [5.10, 5.43] |
| C0 | plain_route_cost | 2187.73 | 18.02 | [2181.00, 2194.46] |
| C0 | interceptions | 2.70 | 1.70 | [2.06, 3.34] |
| C1 | on_time | 5.90 | 0.80 | [5.60, 6.20] |
| C1 | plain_route_cost | 2567.27 | 53.75 | [2547.20, 2587.34] |
| C1 | interceptions | 2.77 | 1.72 | [2.13, 3.41] |
| C2 | on_time | 6.30 | 0.99 | [5.93, 6.67] |
| C2 | plain_route_cost | 2544.63 | 64.18 | [2520.67, 2568.59] |
| C2 | interceptions | 3.47 | 2.43 | [2.56, 4.37] |

Paired differences (same day):

| difference | metric | mean | 95% CI | excludes zero |
|---|---|---|---|---|
| C1 - C0 | on_time | 0.63 | [0.27, 0.99] | yes |
| C1 - C0 | plain_route_cost | 379.53 | [356.38, 402.69] | yes |
| C2 - C1 | on_time | 0.40 | [0.03, 0.77] | yes |
| C2 - C1 | plain_route_cost | -22.63 | [-46.27, 1.01] | no |

Days with any reschedule failure:

- C0: 0 of 30 days
- C1: 30 of 30 days
- C2: 30 of 30 days

Total run time: 41.0 min with 4 workers.

Laiba Rehman (505099) | M. Arsal Saeed (506676) | Ali Salman Mustafa (534732) | M. Rayyan (534733) | instance 38bfda97
