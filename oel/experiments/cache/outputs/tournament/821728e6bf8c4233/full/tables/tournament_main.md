_Laiba Rehman (505099) | M. Arsal Saeed (506676) | Ali Salman Mustafa (534732) | M. Rayyan (534733) | instance 38bfda97_

| opponent                                | agent                            |   games | win               | draw                   | loss                  | mean_cost_of_wins   |   mean_deliveries |   mean_waits |   mean_slips |
|:----------------------------------------|:---------------------------------|--------:|:------------------|:-----------------------|:----------------------|:--------------------|------------------:|-------------:|-------------:|
| patient rival (main table)              | (a) plain replanner              |     100 | 0/100 (0%) [0, 4] | 48/100 (48%) [38, 58]  | 52/100 (52%) [42, 62] |                     |              1.68 |        132   |         62.9 |
| patient rival (main table)              | (b) game search, default weights |     100 | 0/100 (0%) [0, 4] | 48/100 (48%) [38, 58]  | 52/100 (52%) [42, 62] |                     |              1.53 |        292.2 |         40.3 |
| patient rival (main table)              | (c) game search, tuned weights   |     100 | 0/100 (0%) [0, 4] | 62/100 (62%) [52, 71]  | 38/100 (38%) [29, 48] |                     |              1.68 |        308.9 |         38   |
| unconstrained blocker (secondary table) | (a) plain replanner              |     100 | 0/100 (0%) [0, 4] | 99/100 (99%) [95, 100] | 1/100 (1%) [0, 5]     |                     |              1.19 |        543.2 |         12.2 |
| unconstrained blocker (secondary table) | (b) game search, default weights |     100 | 0/100 (0%) [0, 4] | 80/100 (80%) [71, 87]  | 20/100 (20%) [13, 29] |                     |              1.35 |        417.9 |         29.5 |
| unconstrained blocker (secondary table) | (c) game search, tuned weights   |     100 | 0/100 (0%) [0, 4] | 88/100 (88%) [80, 93]  | 12/100 (12%) [7, 20]  |                     |              1.52 |        436   |         31.5 |
