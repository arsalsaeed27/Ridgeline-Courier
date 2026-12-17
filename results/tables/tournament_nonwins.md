_Laiba Rehman (505099) | M. Arsal Saeed (506676) | Ali Salman Mustafa (534732) | M. Rayyan (534733) | instance 38bfda97_

| agent                            | category            | cause                                      |   games |   of_all_games_% |
|:---------------------------------|:--------------------|:-------------------------------------------|--------:|-----------------:|
| (a) plain replanner              | deadlock (waiting)  | rival blocks the route                     |       7 |                7 |
| (a) plain replanner              | deadlock (waiting)  | slip next to the rival, then blocked       |      28 |               28 |
| (a) plain replanner              | fuel or detour loop | going back and forth                       |      48 |               48 |
| (a) plain replanner              | stranded            | fuel stranding after slip-wasted fuel      |      17 |               17 |
| (b) game search, default weights | deadlock (waiting)  | rival blocks the route                     |      29 |               29 |
| (b) game search, default weights | deadlock (waiting)  | slip next to the rival, then blocked       |      34 |               34 |
| (b) game search, default weights | fuel or detour loop | going back and forth                       |       1 |                1 |
| (b) game search, default weights | other               | slip into a dead end                       |       1 |                1 |
| (b) game search, default weights | stranded            | fuel stranding after overrides and detours |      32 |               32 |
| (b) game search, default weights | stranded            | fuel stranding after slip-wasted fuel      |       3 |                3 |
| (c) game search, tuned weights   | deadlock (waiting)  | rival blocks the route                     |      43 |               43 |
| (c) game search, tuned weights   | deadlock (waiting)  | slip next to the rival, then blocked       |      23 |               23 |
| (c) game search, tuned weights   | fuel or detour loop | going back and forth                       |       2 |                2 |
| (c) game search, tuned weights   | other               | step limit                                 |       1 |                1 |
| (c) game search, tuned weights   | stranded            | fuel stranding after overrides and detours |      29 |               29 |
| (c) game search, tuned weights   | stranded            | fuel stranding after slip-wasted fuel      |       2 |                2 |
