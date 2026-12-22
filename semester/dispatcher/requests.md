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
| R9b | Route to stop 4, then the slot 7 risk. | plan_route, query_risk |
| R10 | Plan a route from stop 4 to stop 3 and give its planned cost. | plan_route, simulate |

## Notes on individual requests

- **R9 (failure, kept as recorded):** asked for stop 5, which does not exist (stops are 0 to 4). The model refused to plan to it and answered the slot-7 question from query_risk. The record stays as a failure. The corrected request is R9b.
- **R2 (invented value):** the model said "the east corridor is moderately risky". The system has no corridor concept. The number quoted (P(delay) 0.244, road factor 1.171 for slot 4) is correct. The corridor claim is an invented value, recorded here and not hidden by changing the prompt.

## Dispatcher results (run of 10 requests, then R9b)

| id | tools called | expected | steps | result | trace |
|---|---|---|---|---|---|
| R1 | plan_route | plan_route | 1 | PASS | llm_traces/semester/R1.md |
| R2 | query_risk | query_risk | 1 | PASS (invented corridor claim, see note) | llm_traces/semester/R2.md |
| R3 | plan_route | plan_route, simulate | 1 | FAIL (answer correct, simulate skipped) | llm_traces/semester/R3.md |
| R4 | reschedule | reschedule | 1 | PASS | llm_traces/semester/R4.md |
| R5 | query_risk | query_risk | 1 | PASS | llm_traces/semester/R5.md |
| R6 | plan_route | plan_route, simulate | 1 | FAIL (answer correct, simulate skipped) | llm_traces/semester/R6.md |
| R7 | reschedule | reschedule | 1 | PASS | llm_traces/semester/R7.md |
| R8 | query_risk | query_risk | 1 | PASS | llm_traces/semester/R8.md |
| R9 | query_risk | plan_route, query_risk | 1 | FAIL (request asked for a stop that does not exist) | llm_traces/semester/R9.md |
| R10 | plan_route | plan_route, simulate | 1 | FAIL (answer correct, simulate skipped) | llm_traces/semester/R10.md |
| R9b | plan_route, query_risk | plan_route, query_risk | 2 | PASS | llm_traces/semester/R9b.md |
