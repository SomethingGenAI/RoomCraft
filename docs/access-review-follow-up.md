# Deferred furniture-access check

**Status: planned; no replacement access check is implemented by this PR.**

This records the access part of Luis's review of
[#86](https://github.com/SomethingGenAI/RoomCraft/pull/86), where the original review remains visible.

## What is merged now

[#79](https://github.com/SomethingGenAI/RoomCraft/pull/79) and
[#86](https://github.com/SomethingGenAI/RoomCraft/pull/86) are merged into main.
The independent walkway checker remains available with strict reachability disabled in the
app policy. The minimal integration preserves current placement scoring, fit, operating
clearance, pins and budget.
Its extra AI layout review stays off by default. These choices aim to unblock useful planning
without adding a new access algorithm during integration.

**A plan can pass these relaxed checks while a route to an item is blocked.** This is an
explicit deviation from proposal section 5. Software checks under this policy do not establish
the proposal's access guarantee or physical usability. See the 25 December integration decision
in [decisions](decisions.md).

## What remains to do

Luis suggested a 60 cm standing area on each required access side, plus an independent check
that those areas are reachable from the entrance. Nam prefers practical access and attractive
compact layouts, with fewer blanket spacing requirements. The precise future policy remains
to be agreed; the 60 cm suggestion is not a committed new default here.

Start by comparing the existing enabled checker with the relaxed policy on development rooms.
Include beds against walls, one-sided bed access, narrow passages, and furniture completely cut
off from the entrance. Identify whether configuration of the existing checks is enough before
building a replacement. Preserve sourced opening/movement clearances throughout.

Any eventual access change must be checked independently for the exact room, products, pins
and policy. Compare layout quality, verified-plan success and planning time. State the policy
in K1/K2/K4/K6 evidence; leave held-out evaluation untouched until the team requests it.

## Suggested handoff

Thanh and Luis could agree the engine policy, with Nam helping integration and development
cases. These are suggested takeovers, not assignments. Involve Group B only if the agreed
policy needs a user-facing choice. No UI or engine work is included in this draft.

Luis [approved the minimal #86 integration](https://github.com/SomethingGenAI/RoomCraft/pull/86#pullrequestreview-6509510371)
on 25 December 2026, and it merged after that approval. This follow-up remains planned;
the replacement access check has not been implemented.
