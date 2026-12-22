# Dispatcher requests (Task 4 part 3). Expected tool calls are written before the run.

| id | request | expected tool calls |
|---|---|---|
| R1 | Deliver stop 3 first: plan the route from the depot to stop 3. | plan_route |
| R2 | Is the east corridor risky now? Check the risk for slot 4. | query_risk |
| R3 | What would a route from the depot to stop 2 cost? | plan_route, simulate |
| R4 | Reschedule parcels 4, 9 and 17 with the CSP. | reschedule |
| R5 | How risky is slot 5 for deliveries, and what road factor does that give? | query_risk |
| R6 | Plan a route from the depot to stop 1 and tell me how many cells it has. | plan_route, simulate |
| R7 | Reschedule parcels 0 to 9 and say which ones could not be placed. | reschedule |
| R8 | Check the delay risk in slot 2 for a rush-hour delivery. | query_risk |
| R9 | Route from the depot to stop 5, then tell me whether slot 7 is risky. | plan_route, query_risk |
| R10 | Plan a route from stop 4 to stop 3 and give its planned cost. | plan_route, simulate |
