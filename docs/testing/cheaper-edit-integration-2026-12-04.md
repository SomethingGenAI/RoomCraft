# Cheaper-edit integration — development evidence

Reused Thanh's published 2b65793 rather than rebuilding the edit path. Its typed edit
interpretation chooses the target; saved product vectors rank alternatives, and code
requires both a lower complete item price and a lower delivered total. Other items are
retained and declared pins are independently checked.

The old-base integration had three reproduced preflight bypasses: unsupported must-have,
invalid owned metadata and a wrong feedback variant reached edit interpretation. The
merged path now runs the existing shared preflight first, including pin/Pass conflicts.
It reuses the exact manual-check builder for current source-plan facts and requirements,
rejects mismatched old prices, excludes current disliked attributes, and caps interpretation
by the same remaining request deadline. Final source/delivery eligibility is checked after
verification through the common release gate. Prior positions of unchanged products are
soft preferences; the swapped product gets no inherited pose.

Six new boundary tests pass, including zero-model rejection, current dislike exclusions
and late interpretation stopping before placement. The combined cheaper-route/alternative/
JSON-task suite passed 88 tests. Existing route tests independently verify the cheaper
TORALD replacement and retain the pinned bed's exact pose. No model/provider call ran.

The earlier real Gemini edit that selected a more expensive desk remains in the saved
live evidence. These offline fixes do not erase that observation or establish final K3.
Human/B review and final combined PostgreSQL/browser/CI checks remain separate.

Contributions: Thanh authored the cheaper-edit implementation; Nam integrated it with
current source, preflight, deadline and movement boundaries using Codex gpt-6.1-sol.
