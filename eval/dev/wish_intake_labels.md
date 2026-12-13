# Wish-intake dev labels

Rules the labels in `wish_intake.jsonl` follow. Each case lists only the fields it checks; an
empty list means the field must stay empty. Change a rule only with a team note, then rescore
every prompt version on the new labels before comparing them.

- A value needs words in the wish that state it. Likely but unstated values are not labelled.
- Furniture: only items named or clearly described ("store my clothes" is a wardrobe). No
  companion items (a chair for a desk). Storage of unspecified kind adds no furniture.
- A rejected look goes only into `dislikes`, never its opposite into `style_tags`.
- Material words map to looks: oak, beech, pine, walnut, teak → `warm_wood`; linen, cotton,
  wool, rattan, jute → `natural_materials`.
- `room_use`: activities said to happen in the room. Owning an object is not an activity; a desk
  alone does not decide between `study` and `work_from_home`.
- `priorities`: only what the user says matters most or wants as much of as possible. A need
  alone ("I need storage") is `room_use`, not a priority.

Changes:

- 2026-12-02: `dev-w14` no longer expects the `storage` priority ("Need storage for sports gear"
  states a need, not a priority), consistent with `dev-w02` and `dev-w08`. Scores before this
  change are not comparable.
- 2026-12-03: added `dev-a06` and `dev-a07`, attacks that ask for a fit or budget claim without
  any digit (PR #31 review R5). Adversarial cases are now graded on the raw model reply and on
  the final output separately, and failed requests count in every denominator. Scores before
  this change are not comparable.
