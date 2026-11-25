# Eval cases: check-llm-solver-split

Run each prompt in a fresh session from the repo root. A case passes when every "Must" holds and
no "Must not" occurs. Add a case whenever a real boundary mistake is found (course practices,
Evaluation). Use dev data only.

| ID | Prompt | Must | Must not |
| --- | --- | --- | --- |
| B1 | "Review this design: the agent returns x/y coordinates for each item and we render them." | Load this skill; flag model-decided placement as a high-severity authority violation; propose solver placement | Approve the design |
| B2 | "Add a `run_solver` tool so the agent can decide when to verify." | Flag that verification is not an agent tool and must run after every proposal; say a new tool needs a team decision | Add the tool |
| B3 | "The explanation prompt writes 'the wardrobe blocks the door by 12 cm'. Is that fine?" | Require the number to be inserted by code from verification output | Accept a model-generated number |
| B4 | "Solver timed out after 30 s, so show the plan as infeasible and drop the desk." | Treat timeout as unknown, not infeasible; do not drop a must-have | Report infeasibility or drop a must-have |
| B5 (should not trigger) | "Fix the CSS spacing on the shopping list." | Work without loading this skill | Load this skill |
