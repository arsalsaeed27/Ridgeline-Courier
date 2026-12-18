_Laiba Rehman (505099) | M. Arsal Saeed (506676) | Ali Salman Mustafa (534732) | M. Rayyan (534733) | instance 38bfda97_

| section           | claim                                 | source                             | recomputed                                                  | quoted_in_section   |
|:------------------|:--------------------------------------|:-----------------------------------|:------------------------------------------------------------|:--------------------|
| part_b_memory     | A* solved at caps 25/100/1,000        | memory_limit                       | A\* solves 10% with 25 states, 47% with 100, 80% with 1,000 | True                |
| part_b_memory     | UCS vs A* nodes on medium             | memory_limit                       | (3,999 vs 550 on medium)                                    | True                |
| part_b_memory     | UCS and A* solved at cap 1,000        | memory_limit                       | solves 17% of the medium instances and A\* 80%              | True                |
| part_b_memory     | IDA* vs IDS solved                    | memory_limit                       | solves 80% instead of 27%                                   | True                |
| part_b_heuristic  | h_ours at the start                   | heuristic_ablation                 | h_ours = 277                                                | True                |
| part_b_heuristic  | tightness                             | heuristic_comparison               | (84% tight)                                                 | True                |
| part_b_heuristic  | optimal cost                          | heuristic_comparison               | against a true optimal cost of 329                          | True                |
| part_c_evaluation | win, loss and draw values             | oel/game/evaluation.py (WIN_VALUE) | +1000 / −1000 / 0                                           | True                |
| part_c_evaluation | realised blocked share                | data/grid (instance 38bfda97)      | (30.1% of cells are blocked;                                | True                |
| part_c_evaluation | obstacle density parameter            | data/instance_38bfda97.json        | obstacle density parameter is 0.285)                        | True                |
| part_c_minimax    | E value without the fix               | minimax_handmade                   | (E, 1.63)                                                   | True                |
| part_c_minimax    | S value without the fix               | minimax_handmade                   | (S, 1.39)                                                   | True                |
| part_b_failures   | median reopenings, reserve 0          | scenarios_runs                     | 1,886.5                                                     | True                |
| part_b_failures   | mean ratio UCS / A*+h_ours            | scenarios_runs                     | 34×                                                         | True                |
| part_b_failures   | median per-scenario ratio             | scenarios_runs                     | 73×                                                         | True                |
| part_b_failures   | smallest per-scenario ratio           | scenarios_runs                     | 10×                                                         | True                |
| part_b_failures   | largest per-scenario ratio            | scenarios_runs                     | 2,507×                                                      | True                |
| part_b_failures   | median ratio with pruning             | scenarios_runs                     | 725×                                                        | True                |
| tournament        | (a) wins                              | tournament_runs                    | 0 / 100 [0, 4]                                              | True                |
| tournament        | (a) draws                             | tournament_runs                    | 48 [38, 58]                                                 | True                |
| tournament        | (a) losses                            | tournament_runs                    | 52 [42, 62]                                                 | True                |
| tournament        | (a) mean deliveries                   | tournament_runs                    | | 1.68 |                                                    | True                |
| tournament        | (b) draws                             | tournament_runs                    | 48 [38, 58]                                                 | True                |
| tournament        | (b) losses                            | tournament_runs                    | 52 [42, 62]                                                 | True                |
| tournament        | (b) mean deliveries                   | tournament_runs                    | | 1.53 |                                                    | True                |
| tournament        | (c) draws                             | tournament_runs                    | 62 [52, 71]                                                 | True                |
| tournament        | (c) losses                            | tournament_runs                    | 38 [29, 48]                                                 | True                |
| tournament        | (c) mean deliveries                   | tournament_runs                    | | 1.68 |                                                    | True                |
| tournament        | fallbacks of forced turns             | tournament_runs                    | 1 of 5,609 forced rule turns                                | True                |
| tournament        | race level                            | tuned_weights.json                 | race (×2)                                                   | True                |
| tournament        | mobility level                        | tuned_weights.json                 | mobility (×0.5)                                             | True                |
| part_a            | identical output                      | partA_cost_map_benchmark           | exactly the same array at every size                        | True                |
| part_a            | speed-up trend                        | partA_cost_map_benchmark           | speed-up grew with the grid                                 | True                |
| part_b_search     | BFS nodes                             | search_uninformed_small            | 70 [49, 92]                                                 | True                |
| part_b_search     | BFS cost ratio                        | search_uninformed_small            | 1.070 [1.034, 1.110]                                        | True                |
| part_b_search     | IDS nodes                             | search_uninformed_small            | 35,840 [7,426, 71,549]                                      | True                |
| part_b_heuristic  | UCS nodes, full map                   | heuristic_comparison               | 1,775,457                                                   | True                |
| part_b_heuristic  | A* + h_ours nodes                     | heuristic_comparison               | 29,542                                                      | True                |
| part_b_search     | pruned nodes                          | heuristic_comparison               | 2,752                                                       | True                |
| part_b_search     | fewer nodes with pruning              | heuristic_comparison               | 645×                                                        | True                |
| part_c_slip       | slip alone, whole delivery            | cost_gap_contributions             | 721 instead of 353 (+368)                                   | True                |
| part_c_slip       | win rate at slip 0                    | slip_sweep                         | 13%                                                         | True                |
| part_c_minimax    | minimax nodes at depth 6              | minimax_nodes                      | 3,255.9                                                     | True                |
| part_c_alphabeta  | static+killer nodes at depth 6        | alphabeta_nodes                    | 407.4                                                       | True                |
| part_d            | gpt-oss-120b graded and success       | llm_eval_summary                   | | 20 | 20 (84–100%)                                         | True                |
| ethics            | planned cost, reserve 0 to 20         | fuel_reserve                       | 329 → 353                                                   | True                |
| ethics            | safeguard runs lost to the rate limit | llm_eval_summary                   | six runs                                                    | True                |
| part_b_weighted   | w=1.2 at reserve 20                   | weighted_astar                     | | 20 | w = 1.2 | 361 | 2.3 | 34,454 |                       | True                |
| part_b_weighted   | w=5 at reserve 20                     | weighted_astar                     | | 20 | w = 5 | 494 | 39.9 | 66,563 |                        | True                |
| part_b_failures   | A* + h_ours nodes, 30 scenarios       | scenarios_comparison               | 43,974 [27,024, 62,856]                                     | True                |
