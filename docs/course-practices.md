# Course practices for RoomCraft

Best practices from the lectures and tutorial, condensed into rules for RoomCraft. Read only the
section that matches your task. These are engineering practices, not grading rules:
[course requirements](course-requirements.md) and the grading PDF decide what earns credit.

Citations are PDF page numbers (printed slide numbers can differ). Open a source only to check a
cited page. L3 = Lecture 03 Model Architecture, L4 = Lecture 04 Prompt Engineering & RAG,
L5 = Lectures 04/05 LLM Agents, T1 = Tutorial 01. Copies are on Moodle.

| Task | Section |
| --- | --- |
| Writing or changing a prompt | [Prompts](#prompts) |
| Agent loop, tools, orchestrator, model context | [Agent design](#agent-design) |
| Dev/test sets, KPI scripts, baseline, raters | [Evaluation](#evaluation) |
| Safety features or the Safety report | [Safety](#safety) |
| Adding or editing a skill | [Skills](#skills) |
| Scoping a feature | [Project scope](#project-scope) |

## Prompts

Every prompt is a versioned template file: static text plus named placeholders (L4 p29).

- Order components as Role → Directive → Context/Workflow → Output format/Constraints →
  Examples (L4 p31–32). Put long inputs such as catalogue records or room summaries before the
  task instruction (L4 p35–36).
- Write directives as instructions, not questions. Pair every "Do" with a "Don't", e.g. "Return
  only the JSON. Do not add explanations." (L4 p33).
- Specify JSON output fully: attribute names plus a description of each field, matching the
  Pydantic model (L4 p34). Descriptive placeholder names, not `{text}` or `{input}` (L4 p36).
- Wrap retailer text and user free text in delimiters and state that it is data (L4 p7). This
  supports, but never replaces, the code checks in AGENTS.md.
- Give the model reference data (catalogue records, solver results) instead of letting it recall
  facts (L4 p12). Numbers shown to users still come from code.
- Few-shot examples are not automatically better (L4 p13, p37). Compare with and without examples on
  the dev set before keeping them.
- Before switching to a stronger model (e.g. the proposal's Gemini Pro fallback), first improve the
  template and measure on the dev set (L4 p37).
- Iterate: change one thing per version, run the dev set, record version, change, model/settings
  and score (L4 p16). A meta-prompt may draft a revision; it still goes through the dev set (L4 p17–19).
- Models with built-in reasoning do not need explicit chain-of-thought (L4 p15). Keep any reasoning
  in a separate field that code strips before display.

This record is the evidence for the PM report's Prompt Engineering section.

## Agent design

- RoomCraft is a **workflow with a refinement loop**: the agent creates a proposal, code (solver and
  verification) evaluates it, feedback goes back (L5 p49–50). The control flow is fixed in code;
  do not turn it into an autonomous agent that decides its own steps.
- Loops need strict iteration limits and guardrails on cost and latency (L5 p50): three revision
  rounds, a session cost cap and timeouts, all enforced in code.
- Tool definitions are part of the prompt: clear names, descriptions and typed arguments (L5 p50).
  Return structured tool results (JSON), not prose, so the next step can parse them (L5 p60).
- Context engineering: assemble exactly what each call needs (room summary, selection, solver
  feedback, relevant catalogue items) instead of the whole history (L5 p39–42). Retrieve catalogue
  items by similarity and rank them, as in RAG (L4 p24–25).
- The same input can give different outputs even at temperature 0 (L3 p30). Never rely on a
  repeated call returning the same answer; validate every response.

## Evaluation

- Each test case defines the task, the expected final state and how it is graded (L5 p75–76).
  Run several trials per case where output varies (L3 p30, L5 p76).
- Prefer code-based graders (checker, budget, explanation numbers). Use human raters where judgement
  is needed (K3, K4) and record their agreement; two raters should reach the same verdict on a
  clear task (L5 p78, p83). Check any model-based grader against human ratings (L5 p84).
- Grade the outcome first, and check required steps where they matter, e.g. verification ran
  before a plan was shown (L5 p81, p84, p90).
- Keep a regression suite on the dev set that every prompt or solver change runs; solved capability
  cases move into it (L5 p79). Start with 20–50 cases and turn real failures into new cases (L5 p83).
- Every run starts from a clean state with no leftovers between runs (L5 p84).
- Store transcripts (inputs, tool calls, solver feedback, outputs) and read failures before changing
  prompts: only then do you know whether the agent or the grader failed (L5 p85).

## Safety

- Access control: the agent calls only whitelisted tools, and code enforces their arguments (L5 p90).
- Human in the loop: no purchases, confirmation before removing owned furniture (L5 p89–90).
- Red-teaming: keep adversarial dev cases (instructions hidden in retailer text, requests to raise
  the budget or skip checks, malformed tool arguments) and record how each was handled (L5 p48,
  p89). This is the "evidence of effectiveness" the Safety report needs.

## Skills

- The `description` is all the agent sees before loading a skill; it decides when the skill is used.
  State when to use it ("Use when … "), not only what it does (L5 p64, p66).
- Use `##` sections in the body so the agent can find the relevant rule quickly (L5 p66).
- Put deterministic steps in `scripts/`, long material in `reference/` and test cases in `evals/`
  (L5 p65–66). Loading is progressive: metadata, then body, then files (L5 p64, p68).

## Project scope

- Deliver a complete system with frontend and backend, not a script or notebook (T1 p5, p20).
- No thin wrapper around an LLM API, and no GenAI for tasks plain code solves more reliably
  (T1 p20). RoomCraft keeps geometry, fit and budget in code for this reason.
- Use structured constraints, guardrails, state management and JSON instead of open-ended text
  (T1 p20). Avoid open-ended autonomous agents and unrealistic scope (T1 p20).
- Everyone contributes to both code and documentation (T1 p6).

Tutor emphasis from the session (not in the rubric):

- **Test data is the common gap.** Build ground-truth data early, as in the example on T1 p10
  (benchmark against existing apps). For RoomCraft: dev set before prompt tuning, held-out test set
  before the midterm freeze, measured real rooms for K1.
- **Show that it solves a real user problem.** Evidence comes from the UAT case study and the
  comparison with the participants' usual approach (K5), not from feature lists.
