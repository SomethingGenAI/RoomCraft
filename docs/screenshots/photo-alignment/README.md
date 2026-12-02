# Photo alignment screenshots

Real screenshots of the production build in headless Chromium (1440 × 900), taken by
`eval/photo-alignment/e2e.cjs` in the Furnish studio. Sample room and sample photos; furniture added in Furnish is mock
furniture without prices or verification.

- `side-by-side.png`: 2D plan and the window photo side by side; the new desk appears in both.
- `after-drag.png`: the desk after a drag in the photo and 40 cm of arrow keys in 2D; both views show
  the same spot.
- `align-photo.png`: *Align photo* after clearing the sample marks and marking eight points by hand;
  the plan's wireframe and each mark's error are drawn on the photo.
- `invalid-drag.png`: the desk dragged onto the bed; it is outlined in red and the warning says
  releasing keeps it where it was.
- `depth-behind-chair.png`: entry photo after dropping a MICKE desk onto the floor behind the real desk
  chair, which is not confirmed by the plan; depth makes the chair cover the desk.
- `shelf-behind-bed.png`: a TRAPPEDAL shelf dropped beside the bed in the window photo; the bed, which
  stands in front, covers the shelf's lower right corner.
- `table-behind-dresser.png`: a LINNMON table dropped behind the dresser in the window photo; the dresser
  hides the table and its contact shadow.
