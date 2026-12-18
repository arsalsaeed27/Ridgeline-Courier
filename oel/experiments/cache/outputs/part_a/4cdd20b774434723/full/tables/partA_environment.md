_Laiba Rehman (505099) | M. Arsal Saeed (506676) | Ali Salman Mustafa (534732) | M. Rayyan (534733) | instance 38bfda97_

| dimension                  | classification           | why                                                                                       |
|:---------------------------|:-------------------------|:------------------------------------------------------------------------------------------|
| observable                 | fully observable         | our state (cell, fuel, delivered) and the rival's cell are known at every step            |
| deterministic / stochastic | stochastic               | a move slips with probability 0.25; the rival is deterministic given the state            |
| episodic / sequential      | sequential               | each move changes the fuel, the position and the future route                             |
| static / dynamic           | dynamic                  | the rival moves after every step of ours; the planner's map is static, so it replans      |
| discrete / continuous      | discrete                 | 40x40 cells, a finite set of moves, integer fuel and height                               |
| single / multi-agent       | multi-agent, competitive | the rival wants to stop us (zero-sum on our evaluation)                                   |
| known / unknown            | known                    | the map, the costs, the fuel rules, the slip probability and the rival's policy are known |
