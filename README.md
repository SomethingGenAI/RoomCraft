# RoomCraft

**Furnishing plans with real products, verified to fit your measured room.**

You enter your room, your taste and your budget. RoomCraft gives you a to-scale plan of real, buyable furniture that is checked to fit. An LLM agent picks the products, a constraint solver places them, and code verifies fit and budget. The LLM never decides whether something fits.

Our first users are students, trainees and early employees furnishing a single room in Munich.

## Status

The proposal was approved on 5 Nov 2026 and implementation has not started yet. The full plan, including scope, architecture, KPIs and evaluation, is in [`docs/proposal.md`](docs/proposal.md).

## Working with coding agents

Start with [AGENTS.md](AGENTS.md). It links the project rules, shared skills,
[course requirements](docs/course-requirements.md) and [open architecture decisions](docs/decisions.md).
All coding agents may use the skills in `.claude/skills/`; [the agent guide](docs/agent-guide.md)
explains discovery, permissions and maintenance.

The [setup review](docs/agent-setup-review.md) records the source corrections, skill decisions,
research and validation from 22 Nov 2026.

## Team

Group 15 (Garching), *Foundations and Application of Generative AI*, TUM, WS 2026/27:
Luis Leutbecher · Ishani Budhwar · Nam Tran · Zishan Chen · Akshat Tandon · Cong Thanh Dang · Dennis Bünyat
