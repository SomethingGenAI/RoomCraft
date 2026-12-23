# Illustrated room browser checks - 23 December 2026

## Current PR screenshots

- [Final desktop](final-desktop.png)
- [Final room detail](final-room.png)

These show the live user-edited, unverified draft, including a custom round piece and repositioned furniture. They demonstrate the final warm-white canvas, slim blue-glass windows, narrower radiator art, red reserved-area hatching and wood custom pieces. They are visual development evidence, not a verified layout or UAT result. Production build, lint and all 79 targeted UI/model/artwork tests passed on the final implementation before this screenshot commit.

## Earlier development evidence


Automated checks on the authored 17 square metre example, with one floor plant added through the palette. These are development screenshots, not measured-room, physical-fit or UAT evidence.

- [Desktop](desktop.png): lighter oak floor, furniture SVGs without number markers, storage facing into the room. The selected dresser points right.
- [Selected plant](plant-selected.png): selection bounds remain visible, with no front arrow.
- [Mobile, 390 px](mobile.png): no horizontal document overflow; room, library and properties remain accessible.
- [3D selected plant](plant-3d.png): no front arrow; existing 3D geometry is outside this visual redesign.

Browser actions checked: opening the example, selecting the corrected pieces by keyboard, reading rotations (dresser/wardrobe/chair 270 degrees; desk 90 degrees; nightstand 180 degrees), adding a floor plant, toggling the grid, moving with an arrow key and undoing, and switching between 2D and 3D. The status remains Unverified draft. The desktop plant is rendered with a square accessory footprint even on narrow desks; unit tests cover four aspect ratios.

The initial browser session disconnected during iteration. Checks and screenshots above were repeated in a fresh connected tab. A pointer click during viewport emulation was intercepted by the existing page layout; the same controls were then exercised by keyboard. The existing Three.js shadow-map deprecation warning remains. No live model or catalogue generation, participant testing or held-out evaluation was performed.

- [Nightstand](nightstand.png): final requested half-turn, still 40 by 44 cm in the same footprint.

## Validation

Production build, frontend lint, Ruff check/format (383 files), settings JSON, SVG XML parsing and whitespace checks passed. The full frontend run finished with 371 passed and one unchanged AccessGate accessible-name failure; that failure reproduced on clean main decbdb0 using the same installed dependencies. An earlier 368-test run passed before the four accessory-bound tests were added.

The full Python suite was attempted with two workers and stopped at 1,749 passed, one skipped and two failures: catalogue acquisition intentionally requires a POSIX platform, and the explanation CLI fixture hit a Windows text-encoding error. Backend, solver, schema and evaluation sources are unchanged. An earlier Python attempt used a stale installed schema; correcting PYTHONPATH to this checkout resolved those import-related failures. No full Python pass is claimed.

After the final nightstand change, all 79 targeted App, room geometry, furniture rendering and 3D marker tests passed; production build and lint passed again.

## Architecture follow-up

[Browser screenshot](radiator-reserved-windows.png) shows the live edited room with ivory radiator channels, window frames and red reserved-area hatching. User-edited furniture positions were preserved. Build, lint and 35 targeted furniture/model tests passed; this is development evidence, not UAT.

## Window reference revision

[RoomSketcher window-symbol guidance](https://www.roomsketcher.com/blog/floor-plan-symbols/) describes a thin rectangle with a central line. The final window drawing follows this convention with dark outlines, white fill and matching wall thickness. [Current browser evidence at 100%](window-reference-revision.png). This supersedes the decorative window framing in earlier screenshots. Build, lint and whitespace passed. Visual user approval remains pending.

The user subsequently rejected the thin researched symbol as unreadable. The current rendering uses a 24-pixel illustrative white frame with blue panes and reflection marks; its display thickness projects outward and does not change domain opening dimensions or clearances. Earlier window screenshots are historical, not the current visual state.

## Accepted direction, refined proportions

[Latest window screenshot](windows-refined.png): centred 10-pixel frame, two blue panes, finer outline and restrained reflections. This supersedes the outward-projecting 24-pixel version above. Dennis accepted the design direction and requested these finishing adjustments.
