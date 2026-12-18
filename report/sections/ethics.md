_Laiba Rehman (505099) | M. Arsal Saeed (506676) | Ali Salman Mustafa (534732) | M. Rayyan (534733) | instance 38bfda97_

# Ethics

**Scope and data.** All work is a simulation on one synthetic 40×40 city. It uses no personal data and no real customers, addresses or vehicles. The instance is seeded from our four CMS numbers, which appear in the stamp as course identifiers only.

**The adversary.** The blocker is a simulated rival. We report it as evidence that a single-route plan is fragile. We do not release tuned adversarial settings or code aimed at a real fleet. A real deployment would need operators who can override, pause or re-route robots, and physical safety limits that no simulation can certify.

**Safety margins.** The planner keeps a fuel reserve (20 units) because the zero-margin optimal plan strands under slips. The margin has a cost (planned cost 329 → 353), which we report.

**The LLM dispatcher.** Requests and replies contain only synthetic map data. The Groq key stays in `.env` and is never committed. Every reply is cached and committed, so results can be checked without an API key. We grade the model against our own validator and report its failures: six runs lost to the provider's rate limit, and one ambiguous request (H1) read differently by the two 20B models.

**Honest reporting.** No tested agent wins against the patient blocker (0 of 100 games per agent). The patience rule, its threshold and the tuning seeds were fixed before the runs they govern, and the stop rule was applied when it failed. A tuned setting is described as chosen by a pre-written rule, not as the best possible.

**Open points for the group.** How to disclose AI assistance (our CLAUDE.md forbids AI attribution in documents), and the environmental cost of the experiments, which is small but not zero.
