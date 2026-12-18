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

In every run we made, the NumPy version was faster at all three sizes, and the speed-up grew with the grid: it was lowest on the 20 × 20 corner and highest on the 160 × 160 map. The exact times change from run to run with machine load, so they are not quoted here; they are in `results/tables/partA_cost_map_benchmark` and the figure `results/figures/partA_cost_map_benchmark`. The 160 × 160 map is a synthetic city made by repeating our terrain pattern; it only tests speed. The ratio, not the absolute time, is the point.
