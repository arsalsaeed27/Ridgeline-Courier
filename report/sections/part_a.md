_Laiba Rehman (505099) | M. Arsal Saeed (506676) | Ali Salman Mustafa (534732) | M. Rayyan (534733) | instance 38bfda97_

# Part A: environment, PEAS, cost map and agent type

## PEAS (`results/tables/partA_peas`)
Performance measure, environment, actuators and sensors of the delivery agent.

## Environment classification (`results/tables/partA_environment`)
Fully observable, stochastic (slip 0.25), sequential, dynamic (the rival moves after every step), discrete, multi-agent and competitive, and known.

## Agent type (`results/tables/partA_agent_type`)
Model-based and goal-based (A* plans a route that delivers every stop), with a utility-based component for the window game (weighted evaluation, Alpha-Beta). No learning from experience. A reflex fallback handles a blocked plan.

## Cost map: NumPy lookup vs Python loop (`results/tables/partA_cost_map_benchmark`, `results/figures/partA_cost_map_benchmark`)
The cost map gives the path cost of entering each cell. The vectorised version looks up each cell's value with one NumPy indexing operation; the loop version visits every cell in Python. Both give exactly the same array at every size. Times are best of several repeats on this laptop.

| Grid | Cells | NumPy (ms) | Loop (ms) | Speed-up |
|---|---|---|---|---|
| 20 x 20 (our map, corner) | 400 | 0.002 | 0.07 | 35× |
| 40 x 40 (our full map) | 1,600 | 0.003 | 0.28 | 85× |
| 160 x 160 (our map tiled 4 × 4) | 25,600 | 0.025 | 4.61 | 187× |

The 160 × 160 map is a synthetic city made by repeating our terrain pattern; it only tests speed. The absolute times depend on the machine; the ratio is the point.
