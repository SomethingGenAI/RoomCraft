# Plan/Furnish annotation overlap checks

Date: 2026-12-03. Annotation corrections on top of 66e730f, reviewed locally before Dennis authorized the push.
Preview: http://127.0.0.1:5202/

## Problem and correction

The selected element label originally avoided other labels but could move onto the selected radiator or furniture. Annotation placement now reserves screen-space footprints for every piece, opening, radiator, reserved area and resize handle. Room dimensions, selected-element labels and canvas distance labels share collision avoidance. Expanded dimension editors reserve their larger footprint. Labels choose a nearby free position within the canvas. When no safe space exists, the annotation is omitted rather than covering artwork; the properties panel remains available.

## Automated checks

- Build, lint, all 137 frontend tests, settings JSON parsing and git diff --check passed.
- 29 fixtures (all 16 Studio products, all 8 Plan furniture presets, custom furniture and 4 architecture/area types) each cover 400 combinations: 4 edge positions, 5 zoom levels (40/75/100/150/300%), 4 canvas sizes (180/320/700/1100 px wide) and 5 pan offsets. Total: 11,600 layout combinations. Assert returned label boxes stay on canvas and avoid artwork, handles and earlier labels.
- Extra tests cover the original 80 x 17 cm top-wall radiator, expanded editors, four furniture rotations, long product names, crowded rooms, drawn distance-label boxes and the fully occupied viewport fallback.
- Existing inline dimension-editing regressions now provide realistic 700 x 500 canvas measurements in jsdom instead of its zero-size default.

## Browser measurements

Used the existing integrated browser session on port 5202. DOM label/editor rectangles were compared with projected object/handle footprints using the measured canvas size and zoom. This browser comparison does not call the annotation placement/collision helpers. Distance-label fill rectangles were also captured from the real canvas context. Half-pixel tolerance accounts for browser rounding.

| Scenario | Cases | Label/editor rectangles | Overlaps found |
| --- | ---: | ---: | ---: |
| Plan: 9 existing elements, 5 zooms, 3 viewport widths | 135 | 675 | 0 |
| Plan: open radiator, bed, desk, door and window dimension editors at 3 widths | 15 | 75 | 0 |
| Plan: newly added reserved area | 1 | 5 | 0 |
| Furnish: 6 owned and 2 new items, 5 zooms, 3 widths, 2D and side by side | 240 | 1200 | 0 |
| Furnish: actual canvas distance labels at 3 zooms plus 3 native pan gestures | 27 | 243 | 0 |
| Furnish: invalid native desk drag onto bed, live preview and rejected/restored layout | 2 | 18 | 0 |
| Total | 420 | 2216 | 0 |

Viewport widths: 1440, 1024 and 768 px. Browser selections use the existing accessible element-selection controls; zoom and drag/pan use normal UI inputs and mouse gestures. Photos use the app's sample photos. Test furnishings and the added reserved area are temporary browser state.

## Visual evidence

- [Plan radiator](./plan-radiator.png): name label above the radiator; artwork remains visible.
- [Furnish](./furnish.png): new desk label and distance annotations clear of the furniture.

Screenshots were opened and visually inspected. These are automated developer checks, not real-user UAT. No backend, solver or held-out evaluation was run. No claim is made about every possible room or browser; the no-free-space fallback prevents the old overlapping-label behavior in constrained viewports.

## Integration before push

Incoming PR update 286a3b4 (current Photos/Picks) was merged after local review. Only the AI usage log conflicted; all parent rows were preserved. The combined code passed build, lint and all 148 frontend tests, settings JSON parsing and whitespace checks. The browser evidence above was captured before this incoming merge.

## Later requested name-label behavior

Dennis subsequently requested name-only labels permanently attached above the selected piece, including when a name overlays neighboring furniture. This supersedes the earlier collision-avoidance behavior for selected-piece names. Wall dimensions, distance labels and expanded inline dimension editors still avoid artwork; the anchoring matrix and an intentional overlap regression test the new name-label behavior. Furnish name overlays allow pointer input through to the canvas.
