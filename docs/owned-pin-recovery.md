# Owned furniture and pin/Pass recovery

Backend follow-up to Zishan's [approved #33 review](https://github.com/SomethingGenAI/RoomCraft/pull/33#pullrequestreview-6153577515).
The approval covers `e9b61cb`; the follow-up needs its own review. Nam implemented this
with AI assistance. B retains the room editor, session state and user interactions.

## Where an owned item's category comes from

`roomcraft_schema.room.OwnedItem` has **no category field**. Its `label`, dimensions and
model-extracted ownership do not establish a category. Supply `owned_item_categories`
from explicit, user-confirmed category metadata keyed by the same stable IDs as the
measured room items. B's caller/session owns that metadata. Use canonical catalogue
category IDs, for example `bed`, `desk`, `shelf`, `wardrobe` or `floor_lamp`; an owned
wardrobe may satisfy a wardrobe requirement even when no purchasable wardrobe is eligible.
Labels such as “Shelving” and “Lighting” are not those IDs. Do not derive them from size.
Validation uses the existing intake-to-catalogue vocabulary plus current source catalogue
categories, independent of stock eligibility. The adapter supplies its actual vocabulary;
direct callers may supply trusted catalogue_categories or use the configured catalogue.
A typo such as wardobe returns invalid_owned_category_mapping; it is not silently ignored.

An item without confirmed category metadata remains a retained owned item; it simply
does not satisfy a category requirement. Do not guess or silently delete it. This work
does not add a competing category field to the shared schema. A later field would need
an agreed A/B schema change and migration of B's confirmed metadata.

Reproduce the ownership contract from the repository root using the **synthetic** schema
example (no network, model or database required):

```python
from pathlib import Path

from roomcraft_api.agent_tools import TurnStateError, turn_state_for
from roomcraft_api.intake.catalogue_terms import catalogue_terms
from roomcraft_schema import Room
from roomcraft_schema.intake import WishProfile

room = Room.model_validate_json(Path("schema/examples/room.example.json").read_bytes())
profile = WishProfile(must_haves=["bed", "desk"])
terms = catalogue_terms(profile)
confirmed = {"own_bed": "bed"}  # authored confirmation for this example only
state = turn_state_for(profile, terms, room, owned_item_categories=confirmed)
assert state.owned_item_ids == frozenset({"own_bed"})
assert state.owned_categories == frozenset({"bed"})

# Simulate a later user edit; the previous session mapping is now stale.
room.owned_items[0].mode = "replace"
try:
    turn_state_for(profile, terms, room, owned_item_categories=confirmed)
except TurnStateError as error:
    rejection = error.as_result()
    assert rejection["reason"] == "owned_item_not_retained"
    assert rejection["owned_item_ids"] == ["own_bed"]
else:
    raise AssertionError("Stale ownership must be rejected")

# Caller rebuilds from current confirmed room/session data, then checks requirements again.
rebuilt = turn_state_for(profile, terms, room, owned_item_categories={})
assert not rebuilt.owned_categories
assert rebuilt.must_have_categories == frozenset({"bed", "desk"})
```

Run this with `uv run python`, or run the corresponding regressions:

    uv run pytest api/tests/test_intake_boundary.py api/tests/test_agent_loop.py api/tests/test_agent_catalogue_flow.py

## How the caller handles invalid ownership

`TurnStateError` remains a `ValueError` for existing callers and supplies `as_result()`
for structured handling. Missing or replaced IDs can result from a stale room/session,
not just a programming error. Catch this specific error at B's orchestration boundary,
block the candidate, refresh the room and confirmed metadata, and construct a fresh turn.
Do not catch-and-ignore it and continue with the old state or old verification.

| Reason | Meaning | Recovery |
| --- | --- | --- |
| `owned_item_not_retained` | Mapping refers to IDs absent from the measured room or marked `replace`. `owned_item_ids` lists those IDs. | Rebuild confirmed metadata against the current room; recheck the remaining requirements. |
| `invalid_owned_category_mapping` | Item/category IDs fail shared validation or the category is outside the supported vocabulary. Raw values and tracebacks are absent from the safe response. | Correct the caller's metadata; request confirmation if the category is unknown. |

Both responses have `status: rejected` and
`recovery: rebuild_owned_categories_from_current_room`. Neither changes furniture,
requirements, budget or the room. `fixed` and `place_anywhere` items may count; `replace`
items cannot. Unknown category evidence never grants credit.

## Pin and Pass are conflicting current inputs

A current pin and current Pass/exclusion for the same product cannot both be obeyed.
The dispatcher returns `pin_pass_conflict`, sorted `product_ids`,
`requires_user_action: true`, and `recovery: resolve_pin_or_pass`. This response applies
whether the proposed selection includes or omits the pinned product. It never unpins.

`run_agent_round` stops with `user_action_required`. A known conflict stops before any
model/search call; a conflict appearing during a tool call stops before another model
turn, and remaining calls cannot initiate another catalogue search. Read
`dispatcher.input_rejection()` for the recovery metadata. This is an additive
internal stop reason; B's eventual orchestration must handle it instead of spending more
revision rounds on a decision the model cannot make. This does not add an agent tool.

`selection_from_agent` also checks current exclusions against pins in the **trusted
original plan**, even if caller turn state accidentally omits a pin. It raises the same
`TurnStateError`; no candidate or acceptance is returned.

The user may explicitly unpin the item and retain Pass, or undo Pass and keep the pin.
B owns that interaction and must record a fresh trusted state/revision. Whether to offer
one combined Pass/unpin action remains an open product decision; the backend cannot infer
it from two sets with no event order. Unpinning does not remove a must-have role or authorize
removal of owned furniture. Those protections still apply.

After the user resolves the conflict, rebuild the turn and selection from current
inputs. Conversion clears prior placements, delivery and verification; trusted pricing,
mandatory solve and the independent checker run again. The regression uses real stored
catalogue/query vectors and demonstrates an optional item being explicitly unpinned,
excluded and omitted, the old report becoming stale, and the remaining plan passing a
fresh solve/check. This is authored software evidence, not live model, browser or UAT evidence.

## Handoff and limits

Zishan's new #36 review exposed an adapter priority bug: the agent and shared plan both
use 1 as most important, but conversion inverted that order. The follow-up now preserves
relative order (`rank + 1`). A real recovery regression gives the six-item authored plan
a EUR250 budget: the rule removes the least-important optional floor lamp first, preserves
bed and desk, and independently verifies EUR239.96 without asking the agent again. This
matches the same narrow correction in #36; B's orchestrator is left to B.

A can maintain these guards, error contracts and regressions with agents. B supplies
confirmed category/session metadata, unsupported-requirement choices, pin/Pass interactions
and current verification display. Humans still supply actual measurements, catalogue
installation evidence, image-use permission, style review and UAT. ROO-101/102/103's
photo/live-flow acceptance remains open; no source fact, product approval or UI was changed.

Reproduce the focused checks with the command above plus
api/tests/test_catalogue_agent.py. Historical full-suite and integration results are retained
in [the AI usage log](ai-usage.md) and [PR #37](https://github.com/SomethingGenAI/RoomCraft/pull/37).
New commits need their own current CI results; prior approval or green checks do not transfer.
No frontend acceptance, paid model run, physical/UAT test or held-out evaluation is claimed.

In current #36, a pin/Pass conflict safely produces no plan and no model calls, through
`agent_incomplete` with reason `user_action_required`. B's eventual HTTP/session boundary
must propagate `dispatcher.input_rejection()` or `TurnStateError.as_result()` so users
receive the specific resolution rather than a generic retry. `owned_item_categories`
uses measured `OwnedItem.id`; #36's `owned_access_sides` uses the plan's `OwnedRef.id`.
Both remain caller-confirmed metadata, without new shared fields in this follow-up.
