# RoomCraft: Room Furnishing Plans with Real Products, Verified to Fit Your Measured Room

> Final project proposal for *Foundations and Application of Generative AI*, WS 2026/27, TUM.
> Group 15, Garching. **Approved on 5 Nov 2026**; see [Proposal feedback](#proposal-feedback) at the end.

---

## 1. Proposal title

Group 15, Garching

## 2. Project title

RoomCraft: Room Furnishing Plans with Real Products, Verified to Fit Your Measured Room

## 3. Industry project

No

## 4. Team members

- Luis Leutbecher
- Ishani Budhwar
- Nam Tran
- Zishan Chen
- Akshat Tandon
- Cong Thanh Dang
- Dennis Bünyat

## 5. Project description

### Problem

Furnishing a room is guesswork: furniture that does not fit (a wardrobe blocking the door, no walkway left, a tall shelf under a sloped ceiling), pieces that do not match, and costly returns.

This affects everyone who moves, but students, trainees and early employees moving into small Munich shared-flat or dorm rooms are hit hardest: little space, a tight budget and a fixed move-in date.

Room planners such as IKEA Kreativ let users scan a room and place real products by hand, but choosing a matching, affordable set and arranging it so that everything fits is still left to the user. Chatbots can suggest furniture, but they do not check whether the set fits the measured room.

### Proposed solution

RoomCraft is a web app that turns a measured room into a to-scale furnishing plan of real, buyable products, verified against the user's measurements.

Users enter their room, describe their taste and budget, and receive a plan. An LLM agent picks the products and states layout preferences; a constraint solver places them; fit and budget are checked in code. Only verified plans are shown.

Users refine the plan in plain language and leave with a shopping list.

**MVP scope:** students, trainees or early employees furnishing one room (student bedroom / shared-flat room). This keeps the setting small: one room, a limited catalogue and a clear target group. The same approach later extends to everyone who is moving (see section 9).

### Main functionalities (MVP)

- **Room input:** floor-plan editor for walls, doors with swing area, windows with sill height, radiators and other obstacles, and zones with limited height (sloped ceilings). Furniture the user already owns is entered with its dimensions and kept as a fixed constraint, or marked for replacement.
- **Taste, budget and must-haves:** free-text wishes (“cosy, I work from home”), a short swipe round on catalogue items, a budget and must-have pieces (e.g. desk, armchair).
- **Verified plan:** the agent selects products from a hand-curated catalogue of 80–120 real products and turns the user's taste into weighted layout preferences (e.g. desk near the window, bed against a wall). The solver places the must-haves first, fills the remaining space and budget, and shows the result on a to-scale 2D plan. Every plan passes a mandatory verification step in the backend; plans that violate fit or budget go back to the agent (max. 3 revision rounds) and never reach the user. Conflicts are explained in centimetres, e.g. “This wardrobe blocks the door swing by 12 cm”.
- **Chat edits, swaps and shopping list:** changes in natural language (“swap the desk for a smaller one”, “add an armchair but keep my bed”), mapped to swap, pin, add and remove; pinning items and regenerating the rest; and “find similar for less” (visually similar alternatives with price, style and size difference). Every change is re-solved. Output: shopping list with total price and product links.

### Technical approach

- **Frontend:** React + TypeScript web app; floor-plan editor and plan view on an HTML canvas.
- **Backend:** Python (FastAPI) running the agent loop on Gemini function calling. Agent tools: `search_catalog` (ranked by style a vector), `propose_selection`, `set_layout_preferences`, `explain_conflict`. Placement and verification (solver, fit check, budget check) are not agent tools: the orchestrator runs them after every proposal, so the agent cannot skip them.
- **Solver:** Google OR-Tools CP-SAT. Products are rectangles (rotated 0° or 90°) with height. Hard constraints: walls, door swings, radiators, door/drawer clearances, no tall items in front of windows, item height below the ceiling in sloped zones. Walkway: after solving, a reachability check on a 5 cm grid confirms that every item's access side can be reached from the door with the minimum walkway width; failing layouts are excluded and re-solved. Owned and pinned items are fixed. The agent's layout preferences become weighted soft constraints in the objective.
- **Revision:** if a selection cannot fit at all, a deterministic rule first drops the lowest-priority optional item; the agent is used for what needs judgement, i.e. choosing a smaller substitute that keeps the style.
- **Data:** PostgreSQL for the catalogue (dimensions incl. height, clearances, prices, style tags), rooms, plans and logs. Each product's image embedding is computed once and stored with the product; similarity search runs in memory (cosine similarity), because the catalogue is small. A vector index (e.g. pgvector) is only needed once the catalogue grows.

**Main technical risk:** solver realism (plans that are valid but not sensible), measured by the layout rating in K4. We build the solver and verification first, so that the mid-term already shows verified plans; the frontend, solver and agent share one JSON schema for rooms and plans, fixed in week 1, so the workstreams can develop in parallel.

### Expected novelty

Not a wrapper around an LLM API: the LLM handles taste, language and explanations, while a solver guarantees the geometry within the measured room. The LLM never decides whether something fits.

**Related work:** research systems such as Holodeck (CVPR 2024) and I-Design (2024) show that LLM-generated spatial constraints plus a solver give better layouts than letting the LLM place objects directly, but they generate virtual 3D scenes with arbitrary assets. IKEA Kreativ shows real products in the user's room, but selection and placement are manual.

**New combination:** LLM and solver are both established; our contribution is turning them into a practical purchase workflow. RoomCraft combines (1) the user’s own measured room, (2) furniture they already own as fixed constraints, (3) real, buyable products, (4) a hard budget and (5) explainable fit verification: solver rejections become structured feedback for the agent and explanations in centimetres for the user, and natural-language edits are re-solved. None of the systems above combines all five.

**Measurable:** the main comparison is against how students, trainees and early employees plan today (manual browsing with a room planner, or a general chatbot given the room dimensions), measured in the UAT. An LLM-only variant (same model, no solver) is run on every test room as a secondary check.

## 6. Key deliverables / KPIs

### Success criteria (checked in the final evaluation)

| ID | Criterion | Target |
|----|-----------|--------|
| **K1** | Fit validity | 100 % of shown plans pass an independent geometry checker on 30 test rooms × 3 budget levels; the failure rate of the LLM-only variant is reported for comparison. In addition, plans for 5 real rooms are checked physically (positions marked on the floor with tape) and deviations are reported. |
| **K2** | Plan found | ≥ 90 % of requests produce a valid plan within budget and within 3 revision rounds that contains all must-haves and owned pieces; otherwise the user receives a conflict explanation. To show the benefit of the feedback loop, we report the share of first proposals rejected by verification and the share resolved in each revision round (deterministic rule vs. agent). |
| **K3** | Chat edits | ≥ 85 % of 40 scripted edit commands executed as intended (rated by two team members). |
| **K4** | Style match | ≥ 4/5 average user rating, and preferred over the LLM-only product selection in a blind comparison (both shown as valid layouts in the same plan view). Automatic checks: higher mean CLIP-score (cosine similarity between style description and selected product images) than the LLM-only selection; CLIP is independent of our ranking model.<br>**Layout:** ≥ 4/5 average UAT rating for “Would you arrange your room like this?” |
| **K5** | Effort and usability | UAT participants reach a plan they would buy in less time than with their usual approach; System Usability Scale (SUS) score ≥ 70 within a group of at least 5 target users. |
| **K6** | Speed and cost | Median ≤ 120 s to the first plan, ≤ 30 s per edit, ≤ 0.50 € API cost per plan (logged). |

### Internal test-suite checks

Run on the development set on every change and reported in the appendix.

- Numbers in explanations match the solver output (100 %, automatic check).
- Wish extraction: ≥ 90 % field accuracy on 40 hand-labelled free-text wishes.
- “Find similar for less”: top-3 alternatives rated ≥ 4/5 for style similarity on 20 products, all cheaper and fitting (checked in code), for products where such alternatives exist in the catalogue.

### Evaluation

**Development vs. held-out test set:** prompt optimisation and debugging use only the development set, which runs on every prompt or solver change. The test set (used for K1–K4 and the internal checks) is frozen at the mid-term and untouched until the final evaluation, to avoid overfitting.

**User Acceptance Testing** with students, trainees and early employees who moved into a Munich room in the last 12 months or are about to move: we measure their room together with them, they run the intake, receive a plan, make two chat edits, compare it with their usual approach and blind with the LLM-only selection, rate on 1–5 Likert scales (incl. layout plausibility, K4) and fill in the SUS questionnaire. The user case study also asks how they furnished their current room (new, second-hand, taken over from the previous tenant). Results and missed KPIs are analysed in the UAT Report and the Safety and Reflection Report.

### Deliverables and milestones

- **Mid-term presentation:** floor-plan editor, catalogue and solver produce verified plans; first agent version; frozen test set; team roles, timeline and architecture.
- **Final presentation:** live demo of the full MVP and the evaluation results.
- **Documents:** User Guide; Project Management Report (vision and scope, Gantt chart, system architecture, methods including prompt engineering, team chart, progress, ~60 s pitch video); UAT Report; GenAI Safety and Reflection Report.
- **Team organisation:** four workstreams (floor-plan editor and plan view; solver and verification; agent and LLM features; catalogue and evaluation). Every member codes in a workstream and writes that workstream's parts of the documents; the UAT and the Safety and Reflection Report are each owned by members from different workstreams.
- **Bonus:** live Buy Me a Coffee page (see section 9).

### Optional features (if time permits, in priority order)

1. **Inspiration photo and goal modes:** style tags and colours from a photo (Gemini vision, same schema as the text wishes); goals “most floor space” and “most storage”.
2. **Room scorecard and plan comparison:** walkway comfort, storage efficiency and natural light use (computed), style coherence (LLM-rated, marked as an opinion); two variants side by side (e.g. budget vs. +150 €).
3. **Feng Shui mode (opt-in):** common rules (e.g. bed and desk with a view of the door, no bed under a window) are added to the solver as weighted soft constraints, like the agent’s layout preferences; fit and budget remain hard constraints. A check in code reports which rules the finished plan satisfies; the LLM explains violated rules, and users can address them via chat edits, which are re-solved. Measured: share of rules satisfied vs. the standard plan, with no loss on K1/K2.
4. **Purchase and setup support:** delivery and assembly costs in the budget, check that packages fit through the entrance door, printable placement guide.

**Later ideas:** room scan import (e.g. Apple RoomPlan), room presets such as “WG room in a Munich Altbau”, lighting and decor, adding products by URL, second-hand listings, roommate collaboration.

**Not planned this semester:** 3D/AR view, multiple rooms and whole apartments (planned for the extension beyond students), acoustics.

## 7. GenAI/LLM integration

### Why GenAI

Taste, vague wishes and chat commands are subjective and unstructured, which is where LLMs are strong. Geometry, fit and budget are exact and therefore stay in code (positions, collisions, clearances, heights, walkway reachability, budget totals). Code decides whether a plan may be shown.

### Models and reasons

| Task | Model | Role |
|------|-------|------|
| Wish extraction | `gemini-3.8-flash` with a JSON schema | Turns free text into typed requirements (room use, must-haves, owned items, style tags, priorities, dislikes). Fast, cheap and reliable for structured output. |
| Style ranking and “find similar for less” | `gemini-embedding-2` | Catalogue images and the user's style live in one vector space; swipes shift the user's style vector; nearest neighbours filtered by price and size give cheaper alternatives. One embedding index serves both features. |
| Planning agent | `gemini-3.8-flash` with function calling; a Gemini Pro model only as a fallback after two failed revision rounds | Chooses a coherent product set, sets layout preferences and revises them from solver feedback. Flash keeps latency and cost within K6. |
| Edit commands | `gemini-3.8-flash` | Maps chat messages to typed edits (swap, pin, add, remove) or asks a follow-up question if the request is unclear. |
| Explanations | `gemini-3.8-flash` | Writes short user-facing text from solver results; all numbers are inserted from the solver, not generated by the model. |

### Prompt engineering

JSON-schema outputs validated with Pydantic, few-shot examples for style vocabulary and layout preferences, precise tool descriptions, and self-correction from structured solver feedback. Prompts are versioned and scored on the development set before they replace the previous version.

### Safety

- **No fit claim without verification:** the backend verifies every plan before it is shown; numbers in explanations are checked automatically. The plan states that it is verified against the entered measurements and lists them.
- **Prompt injection:** product names and descriptions from retailers are treated as data, never as instructions; the agent can only call whitelisted tools and cannot change hard constraints or the budget.
- **Privacy:** room plans are stored only with consent and can be deleted at any time.
- **Human in the loop:** RoomCraft never buys anything; removing furniture the user owns requires confirmation.
- A cost cap per session limits API spend.

## 8. Test data or input sources

- **Product catalogue:** 80–120 products, mostly from IKEA plus one further retailer, curated by hand with dimensions incl. height, door/drawer clearances, price, delivery fee, style tags, images and product link. We will look into options to keep prices and availability up to date (e.g. retailer APIs if available, otherwise scheduled check of product pages); plan shows when prices/availability was last checked.
- **Real rooms:** ≥ 10 rooms (team members' flats and dorm rooms) measured by tape as ground truth; 5 of them used for the physical check in K1.
- **Synthetic rooms:** ≥ 20 generated floor plans (varying size, shape, door and window positions, sloped ceilings, radiators) × 3 budget levels (< 300 €, 300–700 €, > 700 €) to stress-test the solver. These are derived from the [Synthetic Bedroom Layouts dataset](https://huggingface.co/datasets/Spatial1ntelligence/synthetic-bedroom-layouts) (4,000 bedroom layouts, CC BY 4.0), to which we add radiators, sloped-ceiling zones and door swings, which it does not contain. Its furniture placements also validate our geometry checker: on the rules the dataset itself enforces (no overlaps, reachability from the door, no blocked windows), the checker must report zero violations.
- **Language test sets:** 40 free-text wishes and 40 edit commands written by the team and pilot users, labelled with the expected result.
- **Split:** the sets above form the held-out test set. Development set (disjoint, used only for prompt optimisation and debugging): ≥ 20 further rooms from the same dataset, 20 wishes and 20 edit commands.
- **Baselines:** the LLM-only variant (same rooms and wishes, same model, no solver; the geometry checker measures its violations) and the participants' usual approach in the UAT.
- **UAT participants:** multiple students, trainees and early employees who moved or are moving into Munich shared flats or dorms, using their own room.
- **Performance evaluation:** see section 6 (K1–K6).

## 9. Intended users / expected value

### Target users

**Initial target group:** students, trainees or early employees moving into a single/double room (shared-flat room or dorm), starting in Munich, where rooms are small and expensive. Focusing on one room and one group keeps the MVP small and lets us recruit UAT participants directly.

Many dorm rooms come furnished and many students buy second-hand; the UAT case study checks how often our target users actually buy new furniture, and furniture they already own is a first-class input for exactly this reason.

**Long-term:** everyone who is moving, e.g. professionals, couples and families furnishing whole apartments. This needs multiple rooms, a larger catalogue and more retailers, which the architecture supports without changing the core approach (solver for fit, LLM for taste).

### Needs

- Certainty that furniture fits before buying.
- Staying within a tight budget.
- A coherent style without design skills.
- Keeping furniture they already own.
- A plan in one evening instead of weekends of browsing.

### Expected value

- A plan of real products in about 1–2 minutes, verified against the user's measurements and within budget.
- Fewer wrong purchases and returns; explanations in centimetres build confidence before buying.
- Changes in one sentence instead of drag-and-drop, and cheaper alternatives on demand.

### Monetisation (bonus)

Live Buy Me a Coffee page with one-off support and tiers linked to concrete roadmap items (e.g. whole-apartment planning, roommate mode, more retailers, second-hand listings).

Promoted to our target users through relevant channels: Munich shared-flat, dorm and expat communities and our UAT participants, not friends, family or classmates. Published example plans for typical Munich rooms serve as shareable content.

We record which segment supports us and interpret the willingness to pay, which also tells us which group to target first when extending beyond students, trainees and early employees. This informs a revenue model beyond the course: free core, paid extras, and clearly labelled retailer affiliate links (where available) that never influence what the solver accepts or how alternatives are ranked.

---

## Proposal feedback

**Decision (Emilija Gjorgjevska, 5 Nov 2026):** green light to continue with this idea. ✅

**One-time feedback:**

- Prioritise the core solver, product catalogue and verified planning workflow before optional features.
- Clarify how product metadata, particularly dimensions and clearances, will be validated and maintained.
- Make a more convincing case that the project is truly engineering-heavy, with custom algorithms and heavy data pre- and post-processing.

**Our reply (Group 15, 5 Nov 2026), in summary:**

- We will prioritise accordingly.
- Clearances show the engineering involved. Even for IKEA products, the listed dimensions alone don't specify the space needed to open doors or drawers, and clearance requirements vary by furniture category. We are exploring how to supplement and validate this metadata, distinguish sourced values from assumptions, and translate it into custom geometric constraints and verification checks.
- For maintaining product data, we are balancing up-to-date information against API calls, latency and rate limits, and are considering caching.
- We will make these contributions clearer as development progresses.
