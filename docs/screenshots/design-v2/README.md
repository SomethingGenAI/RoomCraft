# Design V2 screenshots

Captured from the running app on 2026-12-01. These are real browser captures of
the frontend draft editor, not mockups or solver-verified plans. The older design
is retained in [pr-2](../pr-2/).

Screenshots 03 and 09 were refreshed after adding the four Room size wall fields,
removing the pointer-focus outline and centring the desk accessory along an edge.

Screenshots 03, 09 and 12 were refreshed again for the laptop layout and Luis's
review feedback. Screenshots 18 and 19 show direct label editing. Other interaction
captures document the earlier iteration; unavailable pages remain placeholders in PR #11.

| Screenshot | What it shows |
| --- | --- |
| [01 Welcome](01-welcome.png) | Entry page and course footer. |
| [02 Empty room](02-empty-room.png) | Starting a room without sample furniture. |
| [03 Sample room](03-sample-room.png) | Existing 17 m² sample, palette, toolbar and all four wall lengths. |
| [04 Photos](04-photos-unavailable.png) | Explicitly unavailable placeholder. |
| [05 Ideas](05-ideas-unavailable.png) | Explicitly unavailable placeholder. |
| [06 Picks](06-picks-unavailable.png) | Explicitly unavailable placeholder. |
| [07 Furnish](07-furnish-unavailable.png) | Explicitly unavailable placeholder. |
| [08 Review](08-review-unavailable.png) | Explicitly unavailable placeholder. |
| [09 Furniture properties](09-furniture-properties.png) | Selected bed, dimensions, height, rotation and Delete. |
| [10 Distances and rotation](10-distances-rotation.png) | Measurements enabled, four editable wall distances and a chair rotated 90°. |
| [11 Moved bed](11-moved-bed.png) | Bed dragged from (196, 291) to (140, 190) cm; distances update. |
| [12 Conflict](12-error-blocks-continue.png) | Invalid position, overlay warning and disabled Continue/visited tabs. Undo restored access. |
| [13 Custom oval](13-custom-oval.png) | Renamed and resized custom piece, three shape buttons, editable distances. |
| [14 Delete confirmation](14-delete-confirmation.png) | Confirmation before removing owned furniture; Cancel retained it. |
| [15 Door properties](15-door-properties.png) | Door width, hinge and swing controls, without a Wall selector. |
| [16 Window properties](16-window-clearance.png) | Window width, 10 cm keep-clear depth and sill height. |
| [17 Moved radiator](17-moved-radiator.png) | Radiator dragged from the top to the bottom wall, still wall-snapped. |
| [18 Edit wall label](18-edit-wall-label.png) | Click a wall label and edit its length directly in centimetres. |
| [19 Edit furniture label](19-edit-furniture-label.png) | Click the selected furniture label and edit width/depth directly. |
| [20 Separate dimension labels](20-separated-dimension-labels.png) | Luis's 17 cm near-wall example with separated distance and furniture labels. |
| [21 Invalid furniture outline](21-invalid-furniture-outline.png) | Stronger red tint and 2 px outline on an invalid wardrobe; Continue is blocked. |

The interaction captures show actual selection, edits and pointer drags. They are
engineering evidence, not a usability study. Photos, Ideas, Picks, Furnish and
Review remain placeholders; 3D is an inactive button. Backend/schema acceptance,
solver verification, photo editing and permanent storage are not demonstrated.
