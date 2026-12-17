_Laiba Rehman (505099) | M. Arsal Saeed (506676) | Ali Salman Mustafa (534732) | M. Rayyan (534733) | instance 38bfda97_

| agent type    | used               | what it is in our agent                                                                                                     |
|:--------------|:-------------------|:----------------------------------------------------------------------------------------------------------------------------|
| model-based   | yes                | a model of the map, fuel, hills and tunnels (DeliveryProblem) and of the slip                                               |
| goal-based    | yes                | A* plans a route that delivers every stop; the goal is the delivered mask                                                   |
| utility-based | yes, for the game  | the window game scores positions with a weighted evaluation (utility); Alpha-Beta chooses the move with the best worst case |
| learning      | no                 | no parameter is learned from experience; the evaluation weights are tuned offline on seeds                                  |
| reflex        | only as a fallback | when the plan is blocked, the agent waits or replans from the state it sees                                                 |
