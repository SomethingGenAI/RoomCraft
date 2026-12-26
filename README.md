# RoomCraft

**Real furniture, verified to fit your measured room and budget.**

For students, trainees and early employees furnishing one room in Munich: enter measurements,
taste and budget; receive a to-scale plan, make chat edits and leave with a shopping list.
The LLM selects products and preferences; a solver places them and code verifies every plan.

The integrated Furnish policy checks fit, operating clearance and budget, with strict walkway
connectivity disabled (require_walkway: false). It does not guarantee a route from the door
to every furniture side. The existing reachability checker remains available for policies
that enable it. The extra AI review of a finished layout is off (PREVIEW_REVIEW_LAYOUT=false);
main's v6 placement prompt remains the default, and Thanh's separate v7 is an opt-in preview.
See the [integration decision](docs/decisions.md#25-december-2026--minimal-doorwindow-and-furnish-integration).

## Status and starting point

The [proposal](docs/proposal.md) was approved on 5 Nov 2026. The shared
[schema](schema/README.md) and [planning engine](solver/README.md) now support the implemented
[database → Picks → Furnish flow](docs/live-catalogue.md): source catalogue browsing, exact colour
choices and Likes/Passes, wish intake, agent selection, solving, independent fit/access/budget
checks, manual edits and a shopping list. The HTTP app exposes health, intake, catalogue/style,
`POST /api/plans` and `POST /api/plans/check` endpoints. Changed drafts require fresh verification;
the selected-item shade displays sourced use/operating clearance and never certifies fit.
[Development data and benchmark/freeze tooling](evaluation/README.md), the isolated LLM-only
baseline and gated final/human/reporting tools are included; the required measured held-out set
remains unprepared.

This branch adds [bounded recovery rounds](docs/recovery-round-budgets.md): up to 200 initial
layout attempts, then 200/300/300 per revision, within the existing request deadline. After
one unsuccessful optional removal, recovery can reach the existing agent substitution hook.
The implementation includes generation/embedding deadline wiring; B review and native
acceptance remain pending. These defaults are not a claim about the deployed application.

The [390-product catalogue](data/catalogue/student-room-2026-12-17/README.md) is published in
shared Neon: the previous 300 preserved, plus 90 additions. It now includes 20 wardrobes,
32 shelves, 32 chests, 20 complete floor lamps and 31 clothes/coat/shoe/trolley items. All 390
support self-transport planning; 300 support delivery to 80331 at the recorded date.
English details and eight sampled new photos were checked in the deployed classroom app.
Human/physical review and photo rights remain pending. The ordinary-wall backend policy
is implemented but not deployed. B no longer needs a confirmation control
under Nam's agreed scope; the older planner may still require it until deployment.
The [catalogue operator](docs/catalogue-operator.md) connects bounded acquisition, review, renewal and atomic publication. [Expansion evidence and handoff](docs/catalogue-expansion-handoff-2026-12-16.md) explain current data, testing and integration gaps.

A bounded real Gemini/Neon generation passed exact fit/access/budget checks in an authored
500 × 400 cm room. A subsequent cheaper edit preserved the pinned item but **failed the cheaper
intention**; that receipt is retained. Checked single-swap intent and Zishan's required-field
fix now pass offline; post-fix native acceptance and broader edit semantics remain B work.
A verified result means exact fit, access and budget
checks passed for the supplied inputs; it does not prove edit intent, physical fit, UAT or any KPI target.

Live retrieval uses 390 image-only vectors. The 390 image-plus-sourced-English-text vectors
are stored in Neon but inactive; Thanh retains retrieval lead and decides promotion after
compatible reader deployment/review. All 300 unchanged vectors were reused in each recipe.
The earlier 300-product development comparison is historical evidence, not a measured
quality result for 390 products or a human style/KPI rating. Recipes remain separate.
The [optional Feng Shui profiles](docs/feng-shui.md) add
soft spatial preferences in the solver but are outside the active app; human usability/cultural
review remains pending. The unused theme prototype remains archival. Engine/source tests need no credentials or retailer access;
store integration tests require an explicit disposable database.

The room → selection → solve → verify → display milestone is implemented. Remaining work
includes native/broader edit acceptance, changed-head human review, physical/UAT evidence and final
evaluation against the approved MVP.
The [latest service-review evidence](docs/testing/round8-service-review-2026-12-04.md) records
2,697 Python tests including PostgreSQL/no skips and 222 web tests; these are software
checks, not human approval or KPI results.
The submitted stack is React/TypeScript with canvas, Python/FastAPI, OR-Tools CP-SAT, PostgreSQL
and in-memory embedding similarity. Runtime code lives in `web/`, `api/`, `solver/` and
`schema/`; source artifacts live in `data/catalogue/`, with separate development/evaluation
scripts in `eval/`. These boundaries do not require separate services.

| Reference | Purpose |
| --- | --- |
| [Proposal](docs/proposal.md) | Approved scope, architecture, K1–K6 and tutor feedback |
| **[Course requirements](docs/course-requirements.md)** | Grading checklist, report limits and evidence to collect |
| [Decisions](docs/decisions.md) | Accepted changes and choices to settle during implementation |
| [AGENTS.md](AGENTS.md) | Shared development rules; Claude imports these through `CLAUDE.md` |
| [Course practices](docs/course-practices.md) | Lecture best practices for prompts, agent design, evaluation, safety and skills |
| [AI usage](docs/ai-usage.md) | Evidence for each report's GenAI acknowledgement |

## Local setup

See [supported backend setup](docs/backend-setup.md) for Windows/WSL2, native OR-Tools
requirements, checkout integrity and the explicit disposable test database.

Prerequisites: [uv](https://docs.astral.sh/uv/), Node.js 22+ and Docker. The base app starts without
model credentials using the local Docker defaults. Real catalogue browsing requires an imported
bundle. Live style search needs Gemini access. For planning, also configure the
[text provider and spend limits](#switching-text-models).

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
| `uv run pytest` | Python tests (api, solver, schema, evaluation), in parallel on all cores (~3 min on 4 cores) |
| `uv run pytest -m "not slow"` | Quick loop without the end-to-end planning tests (~45 s); CI still runs everything |
| `uv run pytest -n0 …` | Serial run, e.g. with `--pdb` or when debugging one test |
| `uv run ruff check` / `uv run ruff format` | Lint / format Python (config in `pyproject.toml`) |
| `cd api && uv run alembic revision -m "..."` | New migration in `api/migrations/versions/`, written by hand |
| `npm run build` / `npm run lint` | Type-check, build and lint `web/` |
| `npm test` | Frontend tests (Vitest + Testing Library, jsdom) |
| `uv run python -m roomcraft_api.check_llm` | Lists the configured text and embedding models without generating anything. Check every row, including fallbacks. |

| Folder | Contents |
| --- | --- |
| `api/` | FastAPI app (`roomcraft_api`); settings in `config.py`, all read from env |
| `solver/` | CP-SAT placement package (`roomcraft_solver`), imported by the API in-process |
| `web/` | React + TypeScript (Vite) frontend, styled with Tailwind CSS v4 |
| `schema/` | Shared room/plan schema v1: Pydantic models, generated JSON Schema and TypeScript ([README](schema/README.md)) |
| `data/catalogue/` | Source records, media manifests, portable vectors and dated development evidence |
| `catalog/`, `eval/` | Legacy catalogue placeholder and separate development/evaluation scripts; final evaluation remains pending |

### Switching text models

Copy [`.env.example`](.env.example) to `.env` for a new setup. The example selects
Claude Sonnet for intake and planning. Set the Bedrock and Gemini keys below.
**Change only `LLM_FAMILY` and restart the API** to switch text generation.

| `LLM_FAMILY` | Text provider | Key for text generation |
| --- | --- | --- |
| `claude` | Amazon Bedrock, EU | `AWS_BEARER_TOKEN_BEDROCK` |
| `gpt` | Amazon Bedrock, global | `AWS_BEARER_TOKEN_BEDROCK` |
| `gemini` (default when `LLM_FAMILY` is unset) | Google, 3.8 Flash | `GEMINI_API_KEY` |

Live catalogue embeddings still use `GEMINI_API_KEY` with every text provider.
`uv run python -m roomcraft_api.check_llm` lists text and embedding availability
without sending prompts. The old draft setting `LLM_PROVIDER` has no effect.

Bedrock inference, profile discovery and the price refresh use `BEDROCK_REGION`
(default `eu-central-1`). If you set `AWS_REGION` for an earlier version of this
branch, move that value to `BEDROCK_REGION`. The host's AWS region can differ.

**Bedrock tiers.** The example sets `LLM_TIER=balanced`. Changing only the family
selects Sonnet for Claude or Terra for GPT, for both intake and planning.
Without a tier setting, Claude defaults to Sonnet and GPT to Luna. Explicit
`LLM_INTAKE_TIER` and `LLM_PLANNING_TIER` override the shared tier for each task.
Arrows show the configured fallback for each primary.

| Family | `budget` | `balanced` | `quality` |
| --- | --- | --- | --- |
| Claude 5.5 | Haiku → Sonnet | Sonnet → Haiku | Opus → Sonnet |
| GPT-5.6 | Luna → Terra | Terra → Luna | Sol → Terra |

Bedrock defaults to `LLM_THINKING_LEVEL=low`, the effort tested on all six
profiles. They reject temperature, so the adapter omits it. Gemini keeps its
existing thinking and temperature settings.

Bedrock retries temporary service failures, transport errors and model errors
without an underlying status. Each attempt counts against the same request's
time and spending limits. A full timeout goes directly to the fallback.
Invalid requests and access denials stop immediately.

With `LLM_FAMILY=gemini`, Gemini ignores Bedrock tiers and uses 3.8 Flash →
3.1 Flash-Lite. Legacy setups with neither `LLM_FAMILY` nor a fallback configured
still use Gemini without a fallback.

The [model registry](api/src/roomcraft_api/llm_tiers.json) defines the model IDs
and USD prices per million tokens. Explicit `LLM_MODEL` and `LLM_FALLBACK_MODEL`
IDs override both tasks within their family. Set `LLM_FALLBACK_MODEL=` to disable fallback.
Unknown `eu.` or `global.` IDs fail configuration. Registered IDs for a different
family are ignored so the same settings work across family switches.
Shell variables override `.env.local`, which overrides `.env`.

The default `LLM_MAX_INPUT_BYTES` is 49,152 for GPT and 32,768 for Gemini and
Claude. An explicit value applies to every family. If GPT stops at `input_limit`
after a tool call, check whether an older setting still pins the limit to 32,768.
The [development comparison](eval/results/roo-158-2026-12-24/README.md) covers
the larger GPT histories and shows which cases were replayed.

**Before live planning**, set two values once for the run.

| Setting | What to enter |
| --- | --- |
| `API_USD_TO_EUR` | Euros per US dollar for all generation and embeddings. Keep the rate fixed for comparable runs. |
| `LLM_ATTEMPT_RESERVE_EUR` | A conservative estimate in euros for one call at the input and output limits, including thinking. Allow for the fallback too. Bedrock automatically raises the reserve for a more expensive model. |

[K6](docs/proposal.md#L88) targets a median API cost of at most €0.50 per plan.
Separately, the app enforces `SESSION_SPEND_CAP_EUR` (default €0.50) for each
intake, initial plan or edit request. Retries,
fallbacks and embeddings within a plan share that request's allowance. Before each
call the app checks that the reserve fits. It then replaces the reserve with the
estimated usage cost when both usage and prices are available. Otherwise it keeps
the reserve. The request log's `ledger_eur` includes those retained reservations
and can exceed the actual bill. See [cost accounting](docs/api-cost-accounting.md).

If the next call or retry cannot fit, RoomCraft tries the configured fallback
only if its own reservation fits. Otherwise the request stops. The switch is
logged with both model IDs and `reason=insufficient_reserve`. A rejected
furniture plan does not trigger a model switch.

For example, at 0.92 EUR/USD with the default token and input limits, Sol
reserves €0.339 and Terra €0.136. After one failed Sol call with no usage,
Terra still fits a fresh €0.50 request allowance. At 0.97 EUR/USD the combined
reservation is €0.501, so that same retry stops. Set `LLM_FALLBACK_MODEL=`
for single-model comparisons.

Preview Bedrock prices for `eu-central-1` with `uv run python -m roomcraft_api.llm_prices`
using AWS Pricing credentials. Add `--write` to refresh only the Bedrock entries.
Update [Google's standard text rates](https://aistudio.google.com/docs/pricing) in
the registry directly. Existing Gemini setups that set both `LLM_PRICE_INPUT_EUR_PER_MTOK`
and `LLM_PRICE_OUTPUT_EUR_PER_MTOK` still use that pair for Gemini calls.

**Local Furnish preview.** After configuring the usual database and Gemini settings, load
the tracked [preview profile](config/furnish-preview.env) before starting the API:

```bash
set -a
source config/furnish-preview.env
set +a
uv run uvicorn roomcraft_api.main:app --port 8000
```

In another terminal, run `npm run dev`. This profile uses prompt v5 and its local model
limits. The app keeps approved operating and installation clearances and excludes assumed
human-use margins from its hard constraints. Room boundaries, collision and budget checks
still run. Results from the preview are development evidence.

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
