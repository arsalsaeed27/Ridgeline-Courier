Laiba Rehman (505099) | M. Arsal Saeed (506676) | Ali Salman Mustafa (534732) | M. Rayyan (534733) | instance 38bfda97

# Task 4 definitions (decided)

- **On time:** a parcel is delivered in a slot inside its own window (start slot to start + 3, window width 4). A delivery later than the window end is **late**. A parcel not delivered by the end of the day (slot 8) is **unserved**. Every parcel is exactly one of on time, late or unserved.
- **Interception:** the rival enters a cell on the vehicle's remaining planned path before the vehicle passes it. Each parcel is counted at most once per day.
- **Day:** the fixed 43-parcel set from `semester/data/parcels_38bfda97.json`, with a seed per day for the rival and the slip randomness (`BASE_SEED + 4000 + day`). The disruptions at slots 2 (vehicle breakdown), 4 (rival swarm) and 6 (depot outage) fire every day.
- **CI:** a t-interval over 30 simulated days, with the same seeds for C0, C1 and C2 (paired comparison).
- **C0:** the OEL planner routes each parcel in a fixed order, with no CSP. Disruptions trigger replanning of the remaining route.
- **C1:** the CSP assigns parcels to vehicles and slots, then the OEL planner routes each vehicle. Disruptions trigger a CSP reschedule.
- **C2:** C1 with the risk-aware cost in routing (`semester/risk/riskcost.py`, lambda = 0.7, fuel reserve 0).
- **Metrics:** on-time rate, total route cost, rival interceptions.

## Choices made where the definitions leave a gap (for review)

1. **C0 vehicles.** "Fixed order" is read as parcels in id order, assigned round-robin to the vehicles capable of each one. This ignores time windows, capacity and bays.
2. **Breakdown in C0.** The broken vehicle's queued parcels become unserved, because C0 has no CSP to reassign them. In C1 and C2 they go back into the CSP reschedule.
3. **Reschedule.** C1 and C2 reschedule every parcel not yet picked up, with windows clipped to start no earlier than the current slot. Carried parcels stay with their vehicle.
4. **Rival.** A blocker at search depth 6 (ASSUMED from the OEL instance; the semester instance file names neither the type nor the depth). Its window is 7x7, centred on the vehicle (the brief's "7 x 7 window around your vehicle"), and it searches with the OEL Alpha-Beta. Interception follows the race rule in semester/rival/race.py: the rival intercepts a parcel only if it can reach a cell on the vehicle's remaining route no later than the vehicle does, with ties going to the vehicle. If the rival is outside its window it walks one step towards our planned route.
5. **Slip.** With the instance's slip probability (0.25) a move goes to a random perpendicular neighbour. The vehicle then replans its current leg.
6. **Route cost.** The sum of the plain OEL terrain costs of the cells entered (no hills, no fuel), so all three configurations are priced the same way.
7. **Pickup timing.** A parcel is not picked up before its window opens (C0) or its scheduled slot (C1, C2).
8. **Depot outage.** Blocks departures from the depot during slot 6. The routes start at the depot only at the start of the day, so the outage has no effect unless a departure falls in slot 6. The count is reported as "outage departures delayed".
9. **Fuel.** The day does not track vehicle fuel; the planner's fuel rules apply to each leg.

## Known limitation found in the first day (open decision)

The Task 2 CSP drive-time check (constraint d) counts only the legs from one parcel's destination to the next parcel's origin. It does not count each parcel's own origin-to-destination trip. As a result the C1 schedule assigns vehicles more work than the 800-unit horizon can hold: in day 1 the full routes of the two busiest vehicles cost 2,295 and 2,143 units (see `semester/sim/day.py` output). Most parcels in C1 and C2 are therefore unserved. Fixing this means adding the origin-to-destination trip to constraint (d), which changes Task 2's model. It is not changed here.

## Frozen model: limitations the report must state (Task 4, part 2)

1. **Route bound.** The CSP's route bound (constraint g, 800 per vehicle) counts driving and each parcel's origin-to-destination trip, but **not waits for slot starts**. A vehicle that arrives before its scheduled slot waits, and the simulator counts that time; the bound does not.
2. **Slips.** Slip overhead (extra cost on slipped moves) is counted by the simulator but not by the bound.
3. **Cost metric.** The reported plain route cost uses the plain OEL terrain map (no hills). Each configuration still plans on its own costs (C2 with the risk factor; C0 and C1 without). The simulated clock uses the planner's step costs, which include hills.
4. **Fuel.** The planner uses fuel reserve 0. The simulator does not track vehicle fuel.

## Frozen rival (Task 1, freeze before the 30-day run)

- **Rival type:** blocker. **Search depth:** 6. Both are ASSUMED from the OEL instance (cfg.rival_policy and cfg.rival_depth in data/instance_38bfda97.json), because the semester instance file names neither.
- **Window:** 7x7, centred on the vehicle's current cell (the brief's "7 x 7 window around your vehicle"). Alpha-Beta with the OEL's search, the rival as the minimising player on our evaluation. If the rival is outside that window, it walks one step towards our planned route.
- **Interception (race rule, semester/rival/race.py):** the rival intercepts a parcel if it can reach a cell on the vehicle's remaining planned route no later than the vehicle reaches that cell. Ties go to the vehicle.
- **Result of the 30-game run (semester/report/tables/rival_games_v2.md):** the rival won 30 of 30 games (Wilson 95% interval [0.886, 1.000]). The race rule fires as soon as the rival can reach any cell ahead of the vehicle, so the result reflects route geometry as well as the search. The report must say this.
