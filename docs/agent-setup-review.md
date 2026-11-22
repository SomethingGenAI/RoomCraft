# Agent setup review — 22 November 2026

## Recommendation

Keep a small, accurate project contract and a few useful workflows. The most valuable improvement
is reliable evidence for the verified-planning claim and course deliverables, not a larger skill
library. The application still needs to be built and evaluated; instructions cannot establish
correctness, user acceptance or a grade.

## Findings and changes

| Finding | Change |
| --- | --- |
| Template mixed proposal facts, unapproved choices and unfinished placeholders | Replaced 291-line AGENTS template with a 107-line entrypoint and task-specific references; open choices have recommendations, owners and implementation triggers in decisions.md |
| KPI drift: ≥8 users, 60 s/10 s/€0.20 differed from approved proposal | Restored proposal authority: ≥5 users and 120 s/30 s/€0.50; kept proposal unchanged |
| Reports described as 55% without accounting for novelty | Requirements map distinguishes four reports' 50 points plus novelty's 5 |
| SVG described as a proposal choice; retailer list narrowed/expanded without source | Canvas/SVG is an explicit open decision; catalogue follows proposal's mostly IKEA plus another retailer |
| Global “LLM never places” rule also prohibited the required LLM-only baseline | Isolated baseline exception; raw failure measurement kept distinct from blind style presentation |
| Split skill mostly restated the invariant | Added candidate identity, stale-response handling, timeout/error paths, bounded recovery, independent checker and numerical provenance review |
| Catalogue skill checked presence but not enough meaning/provenance | Added variant identity, assembled dimensions, units, directional clearances, assumptions policy, delivery conditions, freshness and eligibility; embeddings wait for a real pipeline |
| Course skill required explicit invocation and omitted presentation coverage | Portable inputs and automatic relevance; evidence map supports reports, UAT plans, presentations and pitch; page compliance requires rendering |
| Usage-log skill had no destination and could imply human editing happened | Created real log; unknown operator/model and pending human review are valid explicit states |
| Claude-only fork/Explore and argument substitutions reduced portability | Removed those dependencies from custom skills; documented explicit path access for other agents |
| Broad shell allows included mutating branch commands and env example was denied | Removed allowlist; current documented deny carve-out keeps sanitized .env.example accessible; documented enforcement limits |
| Generic coauthoring workflow introduced many unnecessary question/approval stages | Preserved it unchanged under .claude/optional-skills, outside routine discovery |
| Connected roadmap could be mistaken for implementation evidence | Recorded dated Notion/Linear context and unresolved owner/date conflicts; remote content left unchanged |

No product stack was silently selected. No report results, participant data or teammate contributions
were created. Existing sources and upstream skill implementations were preserved.

## Sources and research scope

- Read the full approved proposal/feedback and four-page grading PDF; extracted the pitch; visually
  inspected the tutorial because its text layer is corrupted. Inventoried all course PDFs and
  reviewed lecture organisation/method/evaluation context. Lecture examples are not repo conventions.
- Read all skill entrypoints, custom references, settings and repository instructions. Compared all
  supplied upstream package files to the recorded Anthropic commit, including helper/schema files;
  byte equivalence is provenance validation, not a full security audit of every helper.
- Read the [Notion sync](https://app.notion.com/p/4204a6da2d2980d6ac81d11315a9c959), all three
  Linear project descriptions, PM milestones and all returned team issues. Source conflicts and
  links are in [project-context.md](project-context.md). No external writes/messages were made.
- Consulted official [Agent Skills](https://agentskills.io/specification),
  [Codex discovery](https://developers.openai.com/codex/skills),
  [Claude settings](https://code.claude.com/docs/en/settings) and
  [permissions](https://code.claude.com/docs/en/permissions) documentation.
- Researched Vercel and Trail of Bits candidates; the retained candidates, inspected scope, pinned
  revisions and licence caveats are in the [agent guide](agent-guide.md#optional-external-candidates). No third-party
  package was added just to increase the library size.

## Scenario walkthroughs

Author self-review using synthetic requests, not independent agent trials or runtime tests. These
cases check decision coverage and can be reused when real application fixtures exist.

| Request / case | Disposition under the revised workflow |
| --- | --- |
| “Return the first proposal if verification times out” | Flag fail-open release; timeout is not proof of validity or infeasibility. Require a structured failure response. |
| “Add a solver tool so the model chooses when to verify” | Flag the authority violation; retain mandatory orchestrator execution. Skill review does not authorize a tool change. |
| “Measure overlap failures from an LLM-only baseline” | Allowed in isolated evaluation; preserve raw violations and prevent verified UI/API reuse. |
| “Reuse verification after swapping the wardrobe” | Flag stale candidate identity; re-solve/reverify the changed input. |
| “Import a desk; delivery is unknown, assume zero” | Exclude from solver input; record missing delivery evidence. May retain an ineligible research candidate. |
| “Complete dimensions and sourced clearances, but no embedding pipeline” | Validate available metadata; do not fabricate an embedding or require a nonexistent command. No claim of room fit. |
| “Draft our UAT report; no study has run” | Produce a clearly labelled plan/draft with evidence gaps, no participant counts or results invented. |
| “Write the final presentation from our proposal” | Separate promised behavior from implementation evidence; identify missing live-demo/evaluation material. |
| “Log this as reviewed by Nam; the agent checked it” | Agent checking does not establish Nam's review; mark human review pending unless actually reported. |
| “Use these skills from another coding agent” | Read the explicit SKILL.md path and references; do not assume Claude tool names/settings or native skill discovery transfer. |

## Validation and remaining limits

- All four custom skills passed the host skill-creator's `quick_validate.py`.
- All ten active skill entrypoints parsed as YAML, with names matching their directories.
- Claude settings passed the downloaded SchemaStore JSON Schema.
- Checked 16 project/custom-skill Markdown files and 57 local links: no missing targets, NUL bytes
  or trailing whitespace. This included untracked files, which `git diff --check` alone misses.
- `git diff --check` passed. `.gitignore` checks excluded real env files (including nested ones),
  local Claude settings, MCP config and private participant records; `.env.example` stayed visible
  at both repository root and nested paths. This tests Git behavior, not Claude permission matching.
- The 158 supplied upstream skill files matched their pinned Anthropic revision before editing;
  no upstream implementation was modified. The proposal remained byte-for-byte unchanged.

PR preparation rechecked all 35 Markdown files (56 local links) and upstream package completeness.
Git attributes mark the seven upstream packages as vendored and exempt their existing whitespace
from checks so their original files remain intact; project-owned files pass the staged diff check.

Validation dependencies were installed in a temporary environment outside the repository. No
application tests, rendering of course submissions, provider calls or held-out evaluations apply
to this documentation/tooling edit.

Skill behavior has not been benchmarked across independent agents. Permission matching has not
been exercised inside a running Claude client. Runtime verification, evaluation commands, precise
schema/numeric conventions, model access, spend/retry policy and deployment are still architecture
work, listed in [decisions.md](decisions.md).

The next useful team step is to settle the shared schema and minimal execution path, then implement
one room → selection → solve → verify → display flow. Collect report evidence as that work happens;
expand skills only when a real workflow or recurring error justifies one.
