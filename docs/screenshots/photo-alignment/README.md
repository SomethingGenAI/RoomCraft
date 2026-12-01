# Photo alignment screenshots

Real screenshots of the production build in headless Chromium (1440 × 900), taken by
`eval/photo-alignment/e2e.cjs`. Sample room and sample photos; furniture added in Furnish is mock
furniture without prices or verification.

- `side-by-side.png`: 2D plan and the window photo side by side; the new desk appears in both.
- `after-drag.png`: the desk after a drag in the photo and a 2D edit; both views show the same spot.
- `align-photo.png`: *Align photo* after clearing the sample marks and marking eight points by hand;
  the plan's wireframe and each mark's error are drawn on the photo.
- `invalid-drag.png`: the desk dragged onto the bed; it is outlined in red and the warning says
  releasing keeps it where it was.
- `depth-behind-chair.png`: entry photo with a new side table behind the real desk chair, which is not
  confirmed by the plan; depth makes the chair cover the table.
