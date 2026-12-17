_Laiba Rehman (505099) | M. Arsal Saeed (506676) | Ali Salman Mustafa (534732) | M. Rayyan (534733) | instance 38bfda97 | QUICK, n=1 map, fast planners only_

|   reserve | planner                    |   cost | optimal   |   nodes_expanded |   max_frontier | reopenings   | pruned   |   runtime_s | peak_mem_mb            |
|----------:|:---------------------------|-------:|:----------|-----------------:|---------------:|:-------------|:---------|------------:|:-----------------------|
|         0 | A* + h_mst                 |    329 | yes       |            29542 |          13500 | 4525         | -        |        0.38 | not measured (--quick) |
|         0 | A* + h_ours                |    329 | yes       |            29542 |          13500 | 4525         | -        |        0.43 | not measured (--quick) |
|         0 | Greedy + h_ours            |    485 | no        |            20617 |           7506 | -            | -        |        0.17 | not measured (--quick) |
|         0 | A* + h_ours + fuel pruning |    329 | yes       |             2752 |            852 | 105          | 3878     |        0.12 | not measured (--quick) |
|        20 | A* + h_mst                 |    353 | yes       |            79615 |          17926 | 11456        | -        |        1.07 | not measured (--quick) |
|        20 | A* + h_ours                |    353 | yes       |            79615 |          17926 | 11456        | -        |        1.09 | not measured (--quick) |
|        20 | Greedy + h_ours            |    541 | no        |            17719 |           5948 | -            | -        |        0.15 | not measured (--quick) |
|        20 | A* + h_ours + fuel pruning |    353 | yes       |             7007 |           1156 | 166          | 9318     |        0.21 | not measured (--quick) |
