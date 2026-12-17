_Laiba Rehman (505099) | M. Arsal Saeed (506676) | Ali Salman Mustafa (534732) | M. Rayyan (534733) | instance 38bfda97_

|   instance |   stops |   d_star | algorithm      | solved   | valid_plan   | reason   | goal_test     |   nodes |   runtime_ms |   max_frontier |   cost |   steps |   cost_over_optimal |
|-----------:|--------:|---------:|:---------------|:---------|:-------------|:---------|:--------------|--------:|-------------:|---------------:|-------:|--------:|--------------------:|
|          0 |       1 |        4 | bfs            | True     | True         | solved   | on generation |      10 |       0.0507 |              6 |     10 |       4 |             1       |
|          0 |       1 |        4 | ucs            | True     | True         | solved   | on pop        |      10 |       0.123  |              6 |     10 |       4 |             1       |
|          0 |       1 |        4 | dls(d*)        | True     | True         | solved   | on visit      |       6 |       0.1079 |              5 |     10 |       4 |             1       |
|          0 |       1 |        4 | dls(d*-1)      | False    |              | cutoff   | on visit      |       9 |       0.0856 |              4 |    nan |     nan |           nan       |
|          0 |       1 |        4 | ids            | True     | True         | solved   | on visit      |      20 |       0.2336 |              5 |     10 |       4 |             1       |
|          0 |       1 |        4 | greedy(h_zero) | True     | True         | solved   | on pop        |      14 |       0.1687 |              9 |     10 |       4 |             1       |
|          0 |       1 |        4 | astar(h_zero)  | True     | True         | solved   | on pop        |      10 |       0.1595 |              6 |     10 |       4 |             1       |
|          1 |       2 |        5 | bfs            | True     | True         | solved   | on generation |      17 |       0.1425 |             12 |     21 |       5 |             1       |
|          1 |       2 |        5 | ucs            | True     | True         | solved   | on pop        |      46 |       0.5692 |             17 |     21 |       5 |             1       |
|          1 |       2 |        5 | dls(d*)        | True     | True         | solved   | on visit      |       5 |       0.0586 |              6 |     21 |       5 |             1       |
|          1 |       2 |        5 | dls(d*-1)      | False    |              | cutoff   | on visit      |      22 |       0.1992 |              5 |    nan |     nan |           nan       |
|          1 |       2 |        5 | ids            | True     | True         | solved   | on visit      |      41 |       0.3747 |              6 |     21 |       5 |             1       |
|          1 |       2 |        5 | greedy(h_zero) | True     | True         | solved   | on pop        |      29 |       0.2434 |             14 |     21 |       5 |             1       |
|          1 |       2 |        5 | astar(h_zero)  | True     | True         | solved   | on pop        |      46 |       0.3261 |             17 |     21 |       5 |             1       |
|          2 |       3 |        9 | bfs            | True     | True         | solved   | on generation |      88 |       0.3488 |             22 |     27 |       9 |             1       |
|          2 |       3 |        9 | ucs            | True     | True         | solved   | on pop        |      95 |       0.4569 |             29 |     27 |       9 |             1       |
|          2 |       3 |        9 | dls(d*)        | True     | True         | solved   | on visit      |     177 |       1.1452 |             10 |     27 |       9 |             1       |
|          2 |       3 |        9 | dls(d*-1)      | False    |              | cutoff   | on visit      |     341 |       2.606  |              9 |    nan |     nan |           nan       |
|          2 |       3 |        9 | ids            | True     | True         | solved   | on visit      |     904 |       5.8382 |             10 |     27 |       9 |             1       |
|          2 |       3 |        9 | greedy(h_zero) | True     | True         | solved   | on pop        |     108 |       0.7567 |             22 |     27 |       9 |             1       |
|          2 |       3 |        9 | astar(h_zero)  | True     | True         | solved   | on pop        |      95 |       0.5036 |             29 |     27 |       9 |             1       |
|          3 |       3 |       13 | bfs            | True     | True         | solved   | on generation |     152 |       0.7308 |             29 |     59 |      13 |             1.07273 |
|          3 |       3 |       13 | ucs            | True     | True         | solved   | on pop        |     154 |       1.1371 |             31 |     55 |      15 |             1       |
|          3 |       3 |       13 | dls(d*)        | True     | True         | solved   | on visit      |     245 |       1.7356 |             14 |     59 |      13 |             1.07273 |
|          3 |       3 |       13 | dls(d*-1)      | False    |              | cutoff   | on visit      |    3779 |      23.0058 |             13 |    nan |     nan |           nan       |
|          3 |       3 |       13 | ids            | True     | True         | solved   | on visit      |    9370 |      47.9643 |             14 |     59 |      13 |             1.07273 |
|          3 |       3 |       13 | greedy(h_zero) | True     | True         | solved   | on pop        |     160 |       1.1472 |             29 |     59 |      13 |             1.07273 |
|          3 |       3 |       13 | astar(h_zero)  | True     | True         | solved   | on pop        |     154 |       1.3826 |             31 |     55 |      15 |             1       |
|          4 |       3 |       19 | bfs            | True     | True         | solved   | on generation |     165 |       0.6274 |             20 |     77 |      19 |             1.18462 |
|          4 |       3 |       19 | ucs            | True     | True         | solved   | on pop        |     158 |       0.6574 |             22 |     65 |      21 |             1       |
|          4 |       3 |       19 | dls(d*)        | True     | True         | solved   | on visit      |    2914 |      12.4835 |             20 |     77 |      19 |             1.18462 |
|          4 |       3 |       19 | dls(d*-1)      | False    |              | cutoff   | on visit      |   81913 |     379.922  |             19 |    nan |     nan |           nan       |
|          4 |       3 |       19 | ids            | True     | True         | solved   | on visit      |  203267 |    1205.26   |             20 |     77 |      19 |             1.18462 |
|          4 |       3 |       19 | greedy(h_zero) | True     | True         | solved   | on pop        |     170 |       0.6694 |             20 |     77 |      19 |             1.18462 |
|          4 |       3 |       19 | astar(h_zero)  | True     | True         | solved   | on pop        |     158 |       0.7321 |             22 |     65 |      21 |             1       |
|          5 |       2 |       12 | bfs            | True     | True         | solved   | on generation |      72 |       0.2795 |             12 |     46 |      12 |             1.35294 |
|          5 |       2 |       12 | ucs            | True     | True         | solved   | on pop        |      65 |       0.2749 |             12 |     34 |      12 |             1       |
|          5 |       2 |       12 | dls(d*)        | True     | True         | solved   | on visit      |     874 |       4.2639 |             13 |     46 |      12 |             1.35294 |
|          5 |       2 |       12 | dls(d*-1)      | False    |              | cutoff   | on visit      |    1242 |       5.3232 |             12 |    nan |     nan |           nan       |
|          5 |       2 |       12 | ids            | True     | True         | solved   | on visit      |    3770 |      24.0061 |             13 |     46 |      12 |             1.35294 |
|          5 |       2 |       12 | greedy(h_zero) | True     | True         | solved   | on pop        |      78 |       0.3563 |             12 |     46 |      12 |             1.35294 |
|          5 |       2 |       12 | astar(h_zero)  | True     | True         | solved   | on pop        |      65 |       0.3502 |             12 |     34 |      12 |             1       |
|          6 |       2 |        3 | bfs            | True     | True         | solved   | on generation |       6 |       0.091  |              7 |      7 |       3 |             1       |
|          6 |       2 |        3 | ucs            | True     | True         | solved   | on pop        |       4 |       0.0358 |              6 |      7 |       3 |             1       |
|          6 |       2 |        3 | dls(d*)        | True     | True         | solved   | on visit      |       4 |       0.0369 |              4 |      7 |       3 |             1       |
|          6 |       2 |        3 | dls(d*-1)      | False    |              | cutoff   | on visit      |       4 |       0.0267 |              3 |    nan |     nan |           nan       |
|          6 |       2 |        3 | ids            | True     | True         | solved   | on visit      |       9 |       0.075  |              4 |      7 |       3 |             1       |
|          6 |       2 |        3 | greedy(h_zero) | True     | True         | solved   | on pop        |      13 |       0.0721 |             10 |      7 |       3 |             1       |
|          6 |       2 |        3 | astar(h_zero)  | True     | True         | solved   | on pop        |       4 |       0.0393 |              6 |      7 |       3 |             1       |
|          7 |       1 |        6 | bfs            | True     | True         | solved   | on generation |      26 |       0.1177 |             10 |     26 |       6 |             1       |
|          7 |       1 |        6 | ucs            | True     | True         | solved   | on pop        |      31 |       0.1884 |             10 |     26 |       6 |             1       |
|          7 |       1 |        6 | dls(d*)        | True     | True         | solved   | on visit      |      27 |       0.1263 |              7 |     26 |       6 |             1       |
|          7 |       1 |        6 | dls(d*-1)      | False    |              | cutoff   | on visit      |      41 |       0.185  |              6 |    nan |     nan |           nan       |
|          7 |       1 |        6 | ids            | True     | True         | solved   | on visit      |     102 |       0.5099 |              7 |     26 |       6 |             1       |
|          7 |       1 |        6 | greedy(h_zero) | True     | True         | solved   | on pop        |      30 |       0.1227 |             10 |     26 |       6 |             1       |
|          7 |       1 |        6 | astar(h_zero)  | True     | True         | solved   | on pop        |      31 |       0.1563 |             10 |     26 |       6 |             1       |
|          8 |       3 |       21 | bfs            | True     | True         | solved   | on generation |     207 |       0.8387 |             22 |     59 |      21 |             1       |
|          8 |       3 |       21 | ucs            | True     | True         | solved   | on pop        |     203 |       1.2955 |             20 |     59 |      21 |             1       |
|          8 |       3 |       21 | dls(d*)        | True     | True         | solved   | on visit      |   62156 |     343.581  |             22 |     59 |      21 |             1       |
|          8 |       3 |       21 | dls(d*-1)      | False    |              | cutoff   | on visit      |  116025 |     587.448  |             21 |    nan |     nan |           nan       |
|          8 |       3 |       21 | ids            | True     | True         | solved   | on visit      |  385935 |    2059.15   |             22 |     59 |      21 |             1       |
|          8 |       3 |       21 | greedy(h_zero) | True     | True         | solved   | on pop        |     214 |       0.9213 |             22 |     59 |      21 |             1       |
|          8 |       3 |       21 | astar(h_zero)  | True     | True         | solved   | on pop        |     203 |       0.959  |             20 |     59 |      21 |             1       |
|          9 |       1 |        3 | bfs            | True     | True         | solved   | on generation |       7 |       0.0535 |              5 |     11 |       3 |             1       |
|          9 |       1 |        3 | ucs            | True     | True         | solved   | on pop        |      12 |       0.0665 |              6 |     11 |       3 |             1       |
|          9 |       1 |        3 | dls(d*)        | True     | True         | solved   | on visit      |       8 |       0.0477 |              4 |     11 |       3 |             1       |
|          9 |       1 |        3 | dls(d*-1)      | False    |              | cutoff   | on visit      |       4 |       0.0226 |              3 |    nan |     nan |           nan       |
|          9 |       1 |        3 | ids            | True     | True         | solved   | on visit      |      13 |       0.08   |              4 |     11 |       3 |             1       |
|          9 |       1 |        3 | greedy(h_zero) | True     | True         | solved   | on pop        |      11 |       0.0513 |              6 |     11 |       3 |             1       |
|          9 |       1 |        3 | astar(h_zero)  | True     | True         | solved   | on pop        |      12 |       0.0635 |              6 |     11 |       3 |             1       |
|         10 |       2 |        5 | bfs            | True     | True         | solved   | on generation |      22 |       0.0976 |             13 |     15 |       5 |             1       |
|         10 |       2 |        5 | ucs            | True     | True         | solved   | on pop        |      31 |       0.1764 |             18 |     15 |       7 |             1       |
|         10 |       2 |        5 | dls(d*)        | True     | True         | solved   | on visit      |      32 |       0.1498 |              6 |     15 |       5 |             1       |
|         10 |       2 |        5 | dls(d*-1)      | False    |              | cutoff   | on visit      |      20 |       0.092  |              5 |    nan |     nan |           nan       |
|         10 |       2 |        5 | ids            | True     | True         | solved   | on visit      |      66 |       0.3105 |              6 |     15 |       5 |             1       |
|         10 |       2 |        5 | greedy(h_zero) | True     | True         | solved   | on pop        |      36 |       0.1541 |             15 |     15 |       5 |             1       |
|         10 |       2 |        5 | astar(h_zero)  | True     | True         | solved   | on pop        |      31 |       0.1528 |             18 |     15 |       7 |             1       |
|         11 |       2 |       14 | bfs            | True     | True         | solved   | on generation |      75 |       0.3094 |             11 |     50 |      14 |             1.08696 |
|         11 |       2 |       14 | ucs            | True     | True         | solved   | on pop        |      74 |       0.3366 |             14 |     46 |      14 |             1       |
|         11 |       2 |       14 | dls(d*)        | True     | True         | solved   | on visit      |     994 |       4.2521 |             15 |     50 |      14 |             1.08696 |
|         11 |       2 |       14 | dls(d*-1)      | False    |              | cutoff   | on visit      |    2000 |       8.2473 |             14 |    nan |     nan |           nan       |
|         11 |       2 |       14 | ids            | True     | True         | solved   | on visit      |    6903 |      29.4994 |             15 |     50 |      14 |             1.08696 |
|         11 |       2 |       14 | greedy(h_zero) | True     | True         | solved   | on pop        |      77 |       0.3222 |             11 |     50 |      14 |             1.08696 |
|         11 |       2 |       14 | astar(h_zero)  | True     | True         | solved   | on pop        |      74 |       0.3236 |             14 |     46 |      14 |             1       |
|         12 |       1 |        6 | bfs            | True     | True         | solved   | on generation |      23 |       0.099  |             10 |     26 |       6 |             1.3     |
|         12 |       1 |        6 | ucs            | True     | True         | solved   | on pop        |      28 |       0.1247 |             10 |     20 |       6 |             1       |
|         12 |       1 |        6 | dls(d*)        | True     | True         | solved   | on visit      |       7 |       0.0328 |              7 |     26 |       6 |             1.3     |
|         12 |       1 |        6 | dls(d*-1)      | False    |              | cutoff   | on visit      |      41 |       0.1805 |              6 |    nan |     nan |           nan       |
|         12 |       1 |        6 | ids            | True     | True         | solved   | on visit      |      82 |       0.3915 |              7 |     26 |       6 |             1.3     |
|         12 |       1 |        6 | greedy(h_zero) | True     | True         | solved   | on pop        |      29 |       0.1277 |             10 |     26 |       6 |             1.3     |
|         12 |       1 |        6 | astar(h_zero)  | True     | True         | solved   | on pop        |      28 |       0.1339 |             10 |     20 |       6 |             1       |
|         13 |       3 |       20 | bfs            | True     | True         | solved   | on generation |     150 |       1.0296 |             17 |     80 |      20 |             1.05263 |
|         13 |       3 |       20 | ucs            | True     | True         | solved   | on pop        |     168 |       0.6911 |             14 |     76 |      20 |             1       |
|         13 |       3 |       20 | dls(d*)        | True     | True         | solved   | on visit      |     192 |       0.7384 |             21 |     80 |      20 |             1.05263 |
|         13 |       3 |       20 | dls(d*-1)      | False    |              | cutoff   | on visit      |    7062 |      30.3036 |             20 |    nan |     nan |           nan       |
|         13 |       3 |       20 | ids            | True     | True         | solved   | on visit      |   27044 |     119.717  |             21 |     80 |      20 |             1.05263 |
|         13 |       3 |       20 | greedy(h_zero) | True     | True         | solved   | on pop        |     165 |       0.6835 |             17 |     80 |      20 |             1.05263 |
|         13 |       3 |       20 | astar(h_zero)  | True     | True         | solved   | on pop        |     168 |       0.7315 |             14 |     76 |      20 |             1       |
|         14 |       2 |        7 | bfs            | True     | True         | solved   | on generation |      47 |       0.1893 |             16 |     29 |       7 |             1.16    |
|         14 |       2 |        7 | ucs            | True     | True         | solved   | on pop        |      56 |       0.2545 |             16 |     25 |       9 |             1       |
|         14 |       2 |        7 | dls(d*)        | True     | True         | solved   | on visit      |      75 |       0.3482 |              8 |     29 |       7 |             1.16    |
|         14 |       2 |        7 | dls(d*-1)      | False    |              | cutoff   | on visit      |      91 |       0.3936 |              7 |    nan |     nan |           nan       |
|         14 |       2 |        7 | ids            | True     | True         | solved   | on visit      |     246 |       1.114  |              8 |     29 |       7 |             1.16    |
|         14 |       2 |        7 | greedy(h_zero) | True     | True         | solved   | on pop        |      57 |       0.2188 |             16 |     29 |       7 |             1.16    |
|         14 |       2 |        7 | astar(h_zero)  | True     | True         | solved   | on pop        |      56 |       0.2482 |             16 |     25 |       9 |             1       |
|         15 |       3 |       14 | bfs            | True     | True         | solved   | on generation |     128 |       0.457  |             15 |     62 |      14 |             1       |
|         15 |       3 |       14 | ucs            | True     | True         | solved   | on pop        |     166 |       0.6837 |             19 |     62 |      18 |             1       |
|         15 |       3 |       14 | dls(d*)        | True     | True         | solved   | on visit      |    6896 |      28.9919 |             15 |     62 |      14 |             1       |
|         15 |       3 |       14 | dls(d*-1)      | False    |              | cutoff   | on visit      |    5429 |      39.3174 |             14 |    nan |     nan |           nan       |
|         15 |       3 |       14 | ids            | True     | True         | solved   | on visit      |   20114 |      93.9923 |             15 |     62 |      14 |             1       |
|         15 |       3 |       14 | greedy(h_zero) | True     | True         | solved   | on pop        |     137 |       0.7774 |             15 |     62 |      14 |             1       |
|         15 |       3 |       14 | astar(h_zero)  | True     | True         | solved   | on pop        |     166 |       1.4465 |             19 |     62 |      18 |             1       |
|         16 |       3 |       12 | bfs            | True     | True         | solved   | on generation |     131 |       1.0535 |             24 |     28 |      12 |             1       |
|         16 |       3 |       12 | ucs            | True     | True         | solved   | on pop        |     106 |       0.8437 |             26 |     28 |      12 |             1       |
|         16 |       3 |       12 | dls(d*)        | True     | True         | solved   | on visit      |      72 |       0.6104 |             13 |     28 |      12 |             1       |
|         16 |       3 |       12 | dls(d*-1)      | False    |              | cutoff   | on visit      |    1916 |       9.1764 |             12 |    nan |     nan |           nan       |
|         16 |       3 |       12 | ids            | True     | True         | solved   | on visit      |    4385 |      18.8954 |             13 |     28 |      12 |             1       |
|         16 |       3 |       12 | greedy(h_zero) | True     | True         | solved   | on pop        |     154 |       0.6167 |             24 |     28 |      12 |             1       |
|         16 |       3 |       12 | astar(h_zero)  | True     | True         | solved   | on pop        |     106 |       0.4886 |             26 |     28 |      12 |             1       |
|         17 |       2 |       14 | bfs            | True     | True         | solved   | on generation |      77 |       0.2734 |             12 |     52 |      14 |             1       |
|         17 |       2 |       14 | ucs            | True     | True         | solved   | on pop        |      76 |       0.2991 |             12 |     52 |      14 |             1       |
|         17 |       2 |       14 | dls(d*)        | True     | True         | solved   | on visit      |    2543 |      11.0074 |             15 |     52 |      14 |             1       |
|         17 |       2 |       14 | dls(d*-1)      | False    |              | cutoff   | on visit      |    3690 |      19.1757 |             14 |    nan |     nan |           nan       |
|         17 |       2 |       14 | ids            | True     | True         | solved   | on visit      |   11158 |      49.0381 |             15 |     52 |      14 |             1       |
|         17 |       2 |       14 | greedy(h_zero) | True     | True         | solved   | on pop        |      80 |       0.3648 |             12 |     52 |      14 |             1       |
|         17 |       2 |       14 | astar(h_zero)  | True     | True         | solved   | on pop        |      76 |       0.3214 |             12 |     52 |      14 |             1       |
|         18 |       2 |       14 | bfs            | True     | True         | solved   | on generation |      80 |       0.2974 |             10 |     52 |      14 |             1.36842 |
|         18 |       2 |       14 | ucs            | True     | True         | solved   | on pop        |      73 |       0.3034 |             12 |     38 |      14 |             1       |
|         18 |       2 |       14 | dls(d*)        | True     | True         | solved   | on visit      |    1881 |       8.121  |             15 |     52 |      14 |             1.36842 |
|         18 |       2 |       14 | dls(d*-1)      | False    |              | cutoff   | on visit      |    2696 |      22.594  |             14 |    nan |     nan |           nan       |
|         18 |       2 |       14 | ids            | True     | True         | solved   | on visit      |    8564 |      61.4138 |             15 |     52 |      14 |             1.36842 |
|         18 |       2 |       14 | greedy(h_zero) | True     | True         | solved   | on pop        |      86 |       0.6598 |             10 |     52 |      14 |             1.36842 |
|         18 |       2 |       14 | astar(h_zero)  | True     | True         | solved   | on pop        |      73 |       0.5877 |             12 |     38 |      14 |             1       |
|         19 |       1 |        3 | bfs            | True     | True         | solved   | on generation |       7 |       0.0476 |              5 |     11 |       3 |             1       |
|         19 |       1 |        3 | ucs            | True     | True         | solved   | on pop        |      12 |       0.102  |              6 |     11 |       3 |             1       |
|         19 |       1 |        3 | dls(d*)        | True     | True         | solved   | on visit      |       8 |       0.082  |              4 |     11 |       3 |             1       |
|         19 |       1 |        3 | dls(d*-1)      | False    |              | cutoff   | on visit      |       4 |       0.0384 |              3 |    nan |     nan |           nan       |
|         19 |       1 |        3 | ids            | True     | True         | solved   | on visit      |      13 |       0.1219 |              4 |     11 |       3 |             1       |
|         19 |       1 |        3 | greedy(h_zero) | True     | True         | solved   | on pop        |      11 |       0.091  |              6 |     11 |       3 |             1       |
|         19 |       1 |        3 | astar(h_zero)  | True     | True         | solved   | on pop        |      12 |       0.106  |              6 |     11 |       3 |             1       |
|         20 |       3 |       15 | bfs            | True     | True         | solved   | on generation |     156 |       0.9826 |             19 |     55 |      15 |             1.07843 |
|         20 |       3 |       15 | ucs            | True     | True         | solved   | on pop        |     145 |       1.0833 |             24 |     51 |      15 |             1       |
|         20 |       3 |       15 | dls(d*)        | True     | True         | solved   | on visit      |    2618 |      17.5096 |             16 |     55 |      15 |             1.07843 |
|         20 |       3 |       15 | dls(d*-1)      | False    |              | cutoff   | on visit      |    5655 |      39.9427 |             15 |    nan |     nan |           nan       |
|         20 |       3 |       15 | ids            | True     | True         | solved   | on visit      |   18547 |     131.97   |             16 |     55 |      15 |             1.07843 |
|         20 |       3 |       15 | greedy(h_zero) | True     | True         | solved   | on pop        |     160 |       1.1678 |             19 |     55 |      15 |             1.07843 |
|         20 |       3 |       15 | astar(h_zero)  | True     | True         | solved   | on pop        |     145 |       1.1774 |             24 |     51 |      15 |             1       |
|         21 |       2 |        6 | bfs            | True     | True         | solved   | on generation |      30 |       0.223  |             14 |     16 |       6 |             1       |
|         21 |       2 |        6 | ucs            | True     | True         | solved   | on pop        |      31 |       0.2571 |             17 |     16 |       6 |             1       |
|         21 |       2 |        6 | dls(d*)        | True     | True         | solved   | on visit      |      48 |       0.7862 |              7 |     16 |       6 |             1       |
|         21 |       2 |        6 | dls(d*-1)      | False    |              | cutoff   | on visit      |      41 |       0.5213 |              6 |    nan |     nan |           nan       |
|         21 |       2 |        6 | ids            | True     | True         | solved   | on visit      |     123 |       1.0044 |              7 |     16 |       6 |             1       |
|         21 |       2 |        6 | greedy(h_zero) | True     | True         | solved   | on pop        |      40 |       0.2744 |             14 |     16 |       6 |             1       |
|         21 |       2 |        6 | astar(h_zero)  | True     | True         | solved   | on pop        |      31 |       0.2952 |             17 |     16 |       6 |             1       |
|         22 |       2 |       18 | bfs            | True     | True         | solved   | on generation |      84 |       0.5515 |             10 |     72 |      18 |             1.02857 |
|         22 |       2 |       18 | ucs            | True     | True         | solved   | on pop        |      82 |       0.5978 |             10 |     70 |      18 |             1       |
|         22 |       2 |       18 | dls(d*)        | True     | True         | solved   | on visit      |   15015 |     116.347  |             19 |     72 |      18 |             1.02857 |
|         22 |       2 |       18 | dls(d*-1)      | False    |              | cutoff   | on visit      |   20543 |     141.667  |             18 |    nan |     nan |           nan       |
|         22 |       2 |       18 | ids            | True     | True         | solved   | on visit      |   65877 |     387.493  |             19 |     72 |      18 |             1.02857 |
|         22 |       2 |       18 | greedy(h_zero) | True     | True         | solved   | on pop        |      88 |       0.8676 |             10 |     72 |      18 |             1.02857 |
|         22 |       2 |       18 | astar(h_zero)  | True     | True         | solved   | on pop        |      82 |       0.5159 |             10 |     70 |      18 |             1       |
|         23 |       2 |        5 | bfs            | True     | True         | solved   | on generation |      19 |       0.2329 |             12 |     17 |       5 |             1       |
|         23 |       2 |        5 | ucs            | True     | True         | solved   | on pop        |      31 |       0.4034 |             14 |     17 |       5 |             1       |
|         23 |       2 |        5 | dls(d*)        | True     | True         | solved   | on visit      |      28 |       0.282  |              6 |     17 |       5 |             1       |
|         23 |       2 |        5 | dls(d*-1)      | False    |              | cutoff   | on visit      |      20 |       0.1685 |              5 |    nan |     nan |           nan       |
|         23 |       2 |        5 | ids            | True     | True         | solved   | on visit      |      62 |       0.5401 |              6 |     17 |       5 |             1       |
|         23 |       2 |        5 | greedy(h_zero) | True     | True         | solved   | on pop        |      30 |       0.2323 |             13 |     17 |       5 |             1       |
|         23 |       2 |        5 | astar(h_zero)  | True     | True         | solved   | on pop        |      31 |       0.3078 |             14 |     17 |       5 |             1       |
|         24 |       3 |       13 | bfs            | True     | True         | solved   | on generation |     131 |       0.9078 |             21 |     45 |      13 |             1.07143 |
|         24 |       3 |       13 | ucs            | True     | True         | solved   | on pop        |     154 |       1.1843 |             23 |     42 |      14 |             1       |
|         24 |       3 |       13 | dls(d*)        | True     | True         | solved   | on visit      |    1795 |      12.885  |             14 |     45 |      13 |             1.07143 |
|         24 |       3 |       13 | dls(d*-1)      | False    |              | cutoff   | on visit      |    3040 |      21.3703 |             13 |    nan |     nan |           nan       |
|         24 |       3 |       13 | ids            | True     | True         | solved   | on visit      |    8542 |      62.7671 |             14 |     45 |      13 |             1.07143 |
|         24 |       3 |       13 | greedy(h_zero) | True     | True         | solved   | on pop        |     147 |       0.8956 |             21 |     45 |      13 |             1.07143 |
|         24 |       3 |       13 | astar(h_zero)  | True     | True         | solved   | on pop        |     154 |       1.32   |             23 |     42 |      14 |             1       |
|         25 |       1 |        2 | bfs            | True     | True         | solved   | on generation |       3 |       0.0419 |              3 |      8 |       2 |             1       |
|         25 |       1 |        2 | ucs            | True     | True         | solved   | on pop        |       5 |       0.0527 |              5 |      8 |       2 |             1       |
|         25 |       1 |        2 | dls(d*)        | True     | True         | solved   | on visit      |       3 |       0.0317 |              3 |      8 |       2 |             1       |
|         25 |       1 |        2 | dls(d*-1)      | False    |              | cutoff   | on visit      |       1 |       0.0165 |              2 |    nan |     nan |           nan       |
|         25 |       1 |        2 | ids            | True     | True         | solved   | on visit      |       4 |       0.0549 |              3 |      8 |       2 |             1       |
|         25 |       1 |        2 | greedy(h_zero) | True     | True         | solved   | on pop        |       5 |       0.0489 |              5 |      8 |       2 |             1       |
|         25 |       1 |        2 | astar(h_zero)  | True     | True         | solved   | on pop        |       5 |       0.0503 |              5 |      8 |       2 |             1       |
|         26 |       3 |       21 | bfs            | True     | True         | solved   | on generation |     134 |       0.8158 |             17 |     85 |      21 |             1.13333 |
|         26 |       3 |       21 | ucs            | True     | True         | solved   | on pop        |     113 |       0.8256 |             10 |     75 |      21 |             1       |
|         26 |       3 |       21 | dls(d*)        | True     | True         | solved   | on visit      |   62771 |     383.549  |             22 |     85 |      21 |             1.13333 |
|         26 |       3 |       21 | dls(d*-1)      | False    |              | cutoff   | on visit      |   79474 |     443.038  |             21 |    nan |     nan |           nan       |
|         26 |       3 |       21 | ids            | True     | True         | solved   | on visit      |  299836 |    1379.08   |             22 |     85 |      21 |             1.13333 |
|         26 |       3 |       21 | greedy(h_zero) | True     | True         | solved   | on pop        |     150 |       0.7467 |             18 |     85 |      21 |             1.13333 |
|         26 |       3 |       21 | astar(h_zero)  | True     | True         | solved   | on pop        |     113 |       0.4903 |             10 |     75 |      21 |             1       |
|         27 |       1 |        4 | bfs            | True     | True         | solved   | on generation |      12 |       0.0784 |              6 |     14 |       4 |             1       |
|         27 |       1 |        4 | ucs            | True     | True         | solved   | on pop        |      20 |       0.1016 |             10 |     14 |       4 |             1       |
|         27 |       1 |        4 | dls(d*)        | True     | True         | solved   | on visit      |      16 |       0.0788 |              5 |     14 |       4 |             1       |
|         27 |       1 |        4 | dls(d*-1)      | False    |              | cutoff   | on visit      |       9 |       0.0455 |              4 |    nan |     nan |           nan       |
|         27 |       1 |        4 | ids            | True     | True         | solved   | on visit      |      30 |       0.1632 |              5 |     14 |       4 |             1       |
|         27 |       1 |        4 | greedy(h_zero) | True     | True         | solved   | on pop        |      18 |       0.079  |             10 |     14 |       4 |             1       |
|         27 |       1 |        4 | astar(h_zero)  | True     | True         | solved   | on pop        |      20 |       0.1056 |             10 |     14 |       4 |             1       |
|         28 |       1 |        3 | bfs            | True     | True         | solved   | on generation |       6 |       0.0381 |              5 |      9 |       3 |             1       |
|         28 |       1 |        3 | ucs            | True     | True         | solved   | on pop        |       8 |       0.0531 |              5 |      9 |       3 |             1       |
|         28 |       1 |        3 | dls(d*)        | True     | True         | solved   | on visit      |       5 |       0.0311 |              4 |      9 |       3 |             1       |
|         28 |       1 |        3 | dls(d*-1)      | False    |              | cutoff   | on visit      |       4 |       0.0214 |              3 |    nan |     nan |           nan       |
|         28 |       1 |        3 | ids            | True     | True         | solved   | on visit      |      10 |       0.0667 |              4 |      9 |       3 |             1       |
|         28 |       1 |        3 | greedy(h_zero) | True     | True         | solved   | on pop        |      10 |       0.0464 |              6 |      9 |       3 |             1       |
|         28 |       1 |        3 | astar(h_zero)  | True     | True         | solved   | on pop        |       8 |       0.0445 |              5 |      9 |       3 |             1       |
|         29 |       2 |        7 | bfs            | True     | True         | solved   | on generation |      41 |       0.1672 |             16 |     23 |       7 |             1.21053 |
|         29 |       2 |        7 | ucs            | True     | True         | solved   | on pop        |      47 |       0.2149 |             18 |     19 |       9 |             1       |
|         29 |       2 |        7 | dls(d*)        | True     | True         | solved   | on visit      |      11 |       0.0502 |              8 |     23 |       7 |             1.21053 |
|         29 |       2 |        7 | dls(d*-1)      | False    |              | cutoff   | on visit      |      87 |       0.3897 |              7 |    nan |     nan |           nan       |
|         29 |       2 |        7 | ids            | True     | True         | solved   | on visit      |     176 |       0.7965 |              8 |     23 |       7 |             1.21053 |
|         29 |       2 |        7 | greedy(h_zero) | True     | True         | solved   | on pop        |      54 |       0.214  |             16 |     23 |       7 |             1.21053 |
|         29 |       2 |        7 | astar(h_zero)  | True     | True         | solved   | on pop        |      47 |       0.2202 |             18 |     19 |       9 |             1       |
