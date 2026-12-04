_Laiba Rehman (505099) | M. Arsal Saeed (506676) | Ali Salman Mustafa (534732) | M. Rayyan (534733) | instance 38bfda97_

| rival             | agent                               |   slip |   games | win [95% CI]         | draw [95% CI]          | loss [95% CI]        |   mean_deliveries |   mean_waits |   deadlocks |
|:------------------|:------------------------------------|-------:|--------:|:---------------------|:-----------------------|:---------------------|------------------:|-------------:|------------:|
| greedy_blocker    | plain replanner (wait when blocked) |   0.25 |      30 | 9/30 (30%) [17, 48]  | 8/30 (27%) [14, 44]    | 13/30 (43%) [27, 61] |              3.73 |         98.1 |           8 |
| greedy_blocker    | decision loop, no deadlock rule     |   0.25 |      30 | 2/30 (7%) [2, 21]    | 22/30 (73%) [56, 86]   | 6/30 (20%) [10, 37]  |              2.57 |        348.5 |          22 |
| greedy_blocker    | decision loop + deadlock rule       |   0.25 |      30 | 9/30 (30%) [17, 48]  | 7/30 (23%) [12, 41]    | 14/30 (47%) [30, 64] |              3.57 |         98.3 |           7 |
| greedy_blocker    | plain replanner + deadlock rule     |   0.25 |      30 | 10/30 (33%) [19, 51] | 7/30 (23%) [12, 41]    | 13/30 (43%) [27, 61] |              3.83 |         83.8 |           7 |
| alphabeta_blocker | plain replanner (wait when blocked) |   0.25 |      30 | 0/30 (0%) [0, 11]    | 30/30 (100%) [89, 100] | 0/30 (0%) [0, 11]    |              1.13 |        544.4 |          30 |
| alphabeta_blocker | decision loop, no deadlock rule     |   0.25 |      30 | 0/30 (0%) [0, 11]    | 30/30 (100%) [89, 100] | 0/30 (0%) [0, 11]    |              1.03 |        562.2 |          30 |
| alphabeta_blocker | decision loop + deadlock rule       |   0.25 |      30 | 0/30 (0%) [0, 11]    | 24/30 (80%) [63, 90]   | 6/30 (20%) [10, 37]  |              1.3  |        441   |          26 |
| alphabeta_blocker | plain replanner + deadlock rule     |   0.25 |      30 | 0/30 (0%) [0, 11]    | 23/30 (77%) [59, 88]   | 7/30 (23%) [12, 41]  |              1.17 |        419.6 |          25 |
