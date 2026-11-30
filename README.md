# RoomCraft

**Real furniture, verified to fit your measured room and budget.**

For students, trainees and early employees furnishing one room in Munich: enter measurements,
taste and budget; receive a to-scale plan, make chat edits and leave with a shopping list.
The LLM selects products and preferences; a solver places them and code verifies every plan.

## Status and starting point

The [proposal](docs/proposal.md) was approved on 5 Nov 2026. This engineering branch implements
the shared schema, CP-SAT placement, independent verification, protected-item recovery,
catalogue validation/storage, embeddings, verified cheaper alternatives, optional spatial
feng shui preferences and code-owned explanation facts. The frontend and
HTTP application remain scaffolds; the libraries are not yet a complete user-facing flow.
The [reviewed 80-product catalogue](data/catalogue/expanded-beta.md) covers 18 categories,
including complete beds, desks, seating, tables, stationary storage carts and complete floor
lamps. All 80 support explicit self-transport planning; 78 have checked home-delivery availability
at 80331. Store stock remains unconfirmed. Standard order delivery and self-transport are
separate verified modes; the earlier 20-product exact-quote snapshot remains historical evidence.
Polygon rooms and role-aware optional Feng Shui are implemented. Physical/human validation,
further storage requirements and B production integration remain pending. See
[catalogue status](data/catalogue/README.md), [engine interface](solver/README.md) and
[development evaluation](evaluation/README.md) for implemented behaviour and measured limits.
Nam's separate [local engineering demo](https://github.com/namtran3103/roomcraft-engineering-demo#readme)
has one-command setup and a [supported-furniture guide](https://github.com/namtran3103/roomcraft-engineering-demo#supported-furniture).
It calls these libraries with isolated synthetic fixtures
or the opt-in reviewed real beta selection;
its browser checks do not establish production integration, physical fit or user acceptance.

Build one room → selection → solve → verify → display flow with a small validated development
catalogue, then extend it to the approved MVP. This is a first milestone, not a scope reduction.
The submitted stack is React/TypeScript with canvas, Python/FastAPI, OR-Tools CP-SAT, PostgreSQL
and in-memory embedding similarity. Proposed boundaries are `web/`, `api/`, `solver/`,
`schema/`, `catalog/` and `eval/`; they are not separate-service requirements.

| Reference | Purpose |
| --- | --- |
| [Furniture support](docs/furniture-support.md) | Current categories, requirements for shelves/lamps/other room items, and deferred A handoff |
| [Proposal](docs/proposal.md) | Approved scope, architecture, K1–K6 and tutor feedback |
| **[Course requirements](docs/course-requirements.md)** | Grading checklist, report limits and evidence to collect |
| [Decisions](docs/decisions.md) | Accepted changes and choices to settle during implementation |
| [AGENTS.md](AGENTS.md) | Shared development rules; Claude imports these through `CLAUDE.md` |
| [Course practices](docs/course-practices.md) | Lecture best practices for prompts, agent design, evaluation, safety and skills |
| [AI usage](docs/ai-usage.md) | Evidence for each report's GenAI acknowledgement |

## Local setup

Prerequisites: [uv](https://docs.astral.sh/uv/), Node.js 22+ and Docker. No accounts or keys are
needed to run the scaffold: the defaults point at the local Docker database.

```bash
uv sync                         # Python 3.13 venv with api, solver and pytest
npm install                     # root tooling, then web/ dependencies
docker compose up -d db         # local Postgres on :5432
(cd api && uv run alembic upgrade head)   # apply database migrations
uv run uvicorn roomcraft_api.main:app --reload --port 8000
npm run dev                     # web on http://localhost:5173, /api proxied to :8000
```

The page shows `API: ok` and `Database: ok` when everything is wired. `docker compose down -v`
resets the database.

| Command | Purpose |
| --- | --- |
| `uv run pytest` | Python tests (API, solver, schema, evaluation); database integration needs the explicit test URL below |
| `uv run ruff check` / `uv run ruff format` | Lint / format Python (config in `pyproject.toml`) |
| `cd api && uv run alembic revision -m "..."` | New migration in `api/migrations/versions/`, written by hand |
| `npm run build` / `npm run lint` | Type-check, build and lint `web/` |
| `npm test` | Frontend tests (Vitest + Testing Library, jsdom) |
| `uv run python -m roomcraft_api.check_llm` | Confirms the Gemini key and configured model IDs |

PostgreSQL integration tests create and remove isolated schemas in an explicitly selected
local database whose name ends in `_test`. They never use the application database setting.
With the local Docker service running:

```bash
docker compose exec db createdb -U roomcraft roomcraft_catalogue_test
ROOMCRAFT_TEST_DATABASE_URL=postgresql://roomcraft:roomcraft@127.0.0.1:5432/roomcraft_catalogue_test uv run pytest
```

Create that test database once. Without the test URL, these tests report explicit skips.
The backend CI workflow provides a disposable PostgreSQL 17 service and runs the full suite.

| Folder | Contents |
| --- | --- |
| `api/` | FastAPI app (`roomcraft_api`); settings in `config.py`, all read from env |
| `solver/` | CP-SAT placement package (`roomcraft_solver`), imported by the API in-process |
| `web/` | React + TypeScript (Vite) frontend, styled with Tailwind CSS v4 |
| `schema/` | Shared room/plan schema v1: Pydantic models, generated JSON Schema and TypeScript ([README](schema/README.md)) |
| `data/catalogue/` | Sourced, unapproved research candidates, exact source evidence and review workflows |
| `evaluation/` | Development benchmarks, isolated baseline, independent style/language/human-evidence scoring and gated final-engine tooling |
| `catalog/`, `eval/` | Placeholders; see each README |

**Settings.** Defaults live in `api/src/roomcraft_api/config.py`. To override one, copy
`.env.example` to `.env` and edit it. LLM and embedding work needs `GEMINI_API_KEY` (Google AI
Studio); model IDs, timeouts, retries and the spend cap are settings, not code. Never commit `.env`.

**Hosted database (Neon).** Only for the demo deployment, not for development: Neon project
`snowy-tooth-66999814`, branch `production`, declared in `neon.ts`. The deployment gets its
`DATABASE_URL` (pooled) and `DATABASE_URL_UNPOOLED` (migrations) as environment variables.

## Team and sources

Group 15, Garching, TUM Foundations and Application of Generative AI, WS 2026/27.

| Subgroup | Members | Responsibility |
| --- | --- | --- |
| A — Planning Engine & Data | Luis Leutbecher (architect), Akshat Tandon, Nam Tran, Cong Thanh Dang | Solver, geometry/clearances, independent checker, catalogue, data and benchmarks |
| B — AI & Application | Ishani Budhwar (architect), Dennis Bünyat, Zishan Chen | Editor/plan view, agent, API orchestration, edits, shopping list and integration tests |

Both groups coordinate the schema/orchestrator boundary. Everyone contributes code and docs.
[22 Nov team sync](https://app.notion.com/p/4204a6da2d2980d6ac81d11315a9c959) records roles and the
Thursday sync. Linear tracks [deliverables](https://linear.app/roomcraft/project/project-management-and-deliverables-e69b622e3d87),
[Subgroup A](https://linear.app/roomcraft/project/subgroup-a-planning-engine-and-data-6ab54034306b)
and [Subgroup B](https://linear.app/roomcraft/project/subgroup-b-ai-and-application-b3d44463855a);
Notion holds documentation. Read live tasks for current progress.

The [grading PDF](resources/important_grading_criteria.pdf) is summarised in the course checklist.
[Course practices](docs/course-practices.md) condenses lecture/tutorial best practices with page
citations; open the [PDFs](resources/) only to check a cited page. The [pitch](presentations/RoomCraft%20Pitch.pdf) is a concept story, not
implementation evidence or a commitment to room scanning.

**Unconfirmed:** Notion names Zishan for Gantt work and Thanh for the team chart; earlier meeting
summaries differed, and UAT ownership is unclear. Check owners before assigning. Confirm official
presentation/submission dates on Moodle: the meeting's week of 7 Dec and Linear's 9 Dec are not
verified deadlines. Introduction p. 33 lists three onsite assignments; the meeting said five.

## Shared skills

`.agents/skills/` contains the only copies; **`.claude/skills → ../.agents/skills`** is one directory
symlink. File explorers may expand it to show the same contents. Edit the canonical directory.
Windows checkouts need Git symlink support; otherwise agents can open the canonical paths directly.

Three project workflows cover boundary review, catalogue validation and graded documents.
Five pinned upstream skills support Word/PDF/PowerPoint artifacts, UI design and browser testing;
their `VENDORED.md` files retain provenance/licences. Skill bodies/helpers load only when needed;
check local dependencies before use. Generic skill-authoring/coauthoring packages are not bundled.

Personal Codex/MCP settings stay local and ignored. `.claude/settings.json` is a limited Claude
file-access guardrail, not a cross-agent sandbox. No shared model overrides, hooks or extra services
are needed for this setup.
