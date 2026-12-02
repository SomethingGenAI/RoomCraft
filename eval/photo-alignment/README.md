# Photo alignment evaluation (dev set)

Evidence for the photo ↔ 2D plan alignment in Furnish (goals G1–G12 in the PR description). All four
photos are **development data**: they were used to build the sample plan and to tune nothing else,
but they are not a held-out test set. Results here do not show that alignment generalises to other
rooms or photos. Status labels: *measured* means produced by the commands below on this data.

## Data

- **Photos:** the four sample photos in `web/public/sample-room/` (623 × 830 px, from a public room
  listing in Munich-Sendling). The rights to show them in a live demo or a graded report still need
  to be checked by the team.
- **Reference clicks:** `clicks/round1.json` and `clicks/round2.json`, made with the
  [click page](https://claude.ai/artifact/YTNK3MoSHxRtttpNKwnDM6) by two team members who each saw only
  their own round. Points are exact spots: room and furniture corners, door and radiator edges.
  Round 1 has 58 points, round 2 53. On the 50 points both rounds marked, they differ by a median of
  0.6 px (90 % within 1.6 px). That is tighter than usual for independent people; we cannot verify
  independence beyond the tool hiding the other round.
- **No tape measurements.** The original 17 m² sample plan was sketched from the photos. Nothing in
  this folder is a real-world ground truth in centimetres.

## The sample plan disagreed with its photos

No single pinhole camera could explain the clicks against the sketch: the best camera for the
window view stood about 2 m outside the 3.4 × 5 m room, and the entry view missed by a median of
28 px. `reconstruct.py` therefore fits all four cameras together with the room size, ceiling, door,
radiator and furniture positions (robust least squares, 8 starts). Scale comes only from priors: a
bed frame for a 140 × 200 mattress and a standard 72–76 cm desk height (`PRIORS` lists each one).

| Photo | Points (both rounds) | Median px, sketch plan | Median px, reconstruction | Max px | Focal px | Camera x, y, height cm |
| --- | --- | --- | --- | --- | --- | --- |
| window | 34 | 12.22 | 1.35 | 15.27 | 340.5 | 139, 447, 150 |
| entry | 35 | 28.09 | 1.06 | 7.19 | 342.2 | 334, 41, 152 |
| bed | 18 | 2.59 | 1.29 | 2.04 | 659.3 | 48, 143, 127 |
| desk | 24 | 7.78 | 1.78 | 7.14 | 332.6 | 35, 197, 142 |

| Quantity (cm) | Sketch | All photos | Without window | Without entry | Without bed | Without desk |
| --- | --- | --- | --- | --- | --- | --- |
| Room width | 340 | 386.5 | 385.3 | 388.0 | 386.8 | 385.5 |
| Room depth | 500 | 464.3 | 460.0 | 460.6 | 463.7 | 469.0 |
| Ceiling | 250 | 247.5 | 251.1 | 249.4 | 246.5 | 244.4 |
| Dresser from top wall | 316 | 179.4 | 168.3 | 186.0 | 179.8 | 183.3 |
| Wardrobe length | 80 | 111.4 | 114.3 | 80.0 | 111.1 | 112.0 |
| Desk from top wall | 38 | 57.6 | 51.0 | 54.2 | 58.5 | 62.4 |
| Door from left wall | 66 | 60.4 | 62.6 | 66.0 | 58.6 | 59.4 |
| Bed length | 209 | 202.3 | 199.5 | 196.4 | 202.2 | 205.1 |

The three 0.5× photos share a focal length within 3 % and the bed photo is almost exactly 2× longer,
as for a phone's ultra-wide and main lenses; nothing in the fit asked for that. Leaving out any one
photo moves room size and most furniture by less than 10 cm. The wardrobe's length is only seen in
the entry photo and is not determined without it. The reconstructed layout replaced the sketch in
`web/src/pages/plan/model/sample.ts` (window span, chair and window reserve stay estimates).

## G3: alignment accuracy (measured)

`web/src/pages/furnish/photo/evaluation.test.ts` runs the product's own camera solver. Round 2
measures every camera; floor errors compare where a round-2 floor click lands with the plan position.

| Photo | Method | Points | Median px (% diag.) | Max px (% diag.) | Floor points | Floor median cm | Floor max cm |
| --- | --- | --- | --- | --- | --- | --- | --- |
| window | shipped (round-1 marks, full reconstruction) | 16 | 1.9 (0.2 %) | 3.2 (0.3 %) | 5 | 3 | 12.5 |
| entry | shipped (round-1 marks, full reconstruction) | 16 | 1.2 (0.1 %) | 7.3 (0.7 %) | 7 | 2.3 | 6.9 |
| bed | shipped (round-1 marks, full reconstruction) | 9 | 1.3 (0.1 %) | 2.4 (0.2 %) | 5 | 1 | 3.6 |
| desk | shipped (round-1 marks, full reconstruction) | 12 | 2.8 (0.3 %) | 6.7 (0.6 %) | 5 | 4.4 | 10.9 |
| window | leave-one-photo-out, 6 marks | 11 | 8.4 (0.8 %) | 24.9 (2.4 %) | 2 | 23.2 | 23.2 |
| entry | leave-one-photo-out, 6 marks | 11 | 5.5 (0.5 %) | 18.4 (1.8 %) | 4 | 17.2 | 28.8 |
| bed | leave-one-photo-out, 6 marks | 3 | 4.2 (0.4 %) | 8 (0.8 %) | 1 | 2.4 | 2.4 |
| desk | leave-one-photo-out, 6 marks | 6 | 3.9 (0.4 %) | 10.4 (1 %) | 1 | 3.5 | 3.5 |
| window | leave-one-photo-out, all marks | 16 | 2.9 (0.3 %) | 10.3 (1 %) | 5 | 3.6 | 17.6 |
| entry | leave-one-photo-out, all marks | 16 | 6.4 (0.6 %) | 14.7 (1.4 %) | 7 | 17.7 | 22.5 |
| bed | leave-one-photo-out, all marks | 9 | 2.8 (0.3 %) | 6.4 (0.6 %) | 5 | 1.4 | 8.6 |
| desk | leave-one-photo-out, all marks | 12 | 3.3 (0.3 %) | 9.4 (0.9 %) | 5 | 3 | 14.6 |

- **Shipped sample alignment** (round-1 marks, the plan built from all photos) meets the agreed pixel
  targets on all four photos (median ≤ 1 %, maximum ≤ 2 % of the 1038 px diagonal) and the floor
  median (≤ 5 cm). The floor **maximum misses 10 cm** on the window (12.5 cm) and desk (10.9 cm) photos.
- **A new photo against a plan built without it** is the closer analogue of a user. With all marks the
  pixel targets hold; floor errors reach 15–23 cm on the window and entry views. With only 6 marks the
  window view also misses the pixel maximum (2.4 %). Two causes we can see: the plan built without the
  entry photo cannot know the wardrobe, and on 0.5× photos one pixel on floor 4–5 m away spans
  several centimetres.
- These are self-consistency results against reconstructed geometry, not real-world accuracy.

## G3a: synthetic cameras (measured)

`camera.test.ts` recovers random cameras inside the reconstructed room exactly from clean points
(position < 0.5 cm, focal < 0.2 %) and, with ±1.5 px click noise, puts floor points within 2 cm
(median) and 5 cm (90th percentile). A one-off benchmark of 22 such cameras with ±0.6 px noise gave a
0.27 cm median, 0.8 cm maximum and 10 ms median solve time.

## End to end in a browser (measured)

`e2e.cjs` drives the production build in headless Chromium through the Furnish studio and writes
`results/e2e.json` (screenshots: `docs/screenshots/photo-alignment/`). Last run (after merging the
studio), all 17 checks passed: the sample photo aligned (1.8 px); a photo drag moved the desk in the
plan; arrow keys in 2D moved it 40 cm and the photo followed; dropping it on the bed was outlined in
red with a live warning and refused on release with the 2D message, and the photo kept exactly its size
and position while the warning came and went (the pushed version before this fix changed height from 466
to 400 px in the same drag); the plan's unmarked desk chair
did not cover new furniture; a kept-in-place piece did not move; eight hand marks gave a good
alignment (1.6 px); dragging side by side at 4× CPU slowdown with depth on ran at p95 16.7 ms with no
task over 50 ms; a shelf dropped beside the bed showed the bed's own photo pixels where the bed stands in front
of it (checked pixel by pixel; before the fix of 2 Dec, depth was right but the photo was redrawn about
a third lower than intended, because depth cells are not square); a table dropped behind the dresser left
the dresser's photo pixels untouched by its contact shadow (median difference 1 level over ten points
whose camera ray passes through the dresser; the previous build darkened them by a median of 14); a
MICKE desk dropped onto the entry
photo landed within 1 cm of the floor point under the pointer, and the real chair hid 781 of its depth cells; no request left the app's own origin and
nothing was uploaded (the depth model and its runtime come from the app's own server).

Headless Chromium renders without a GPU, so frame times on a laptop should be lower; a run on a team
laptop is still missing. In the development server, React's development mode alone causes long tasks;
always measure the production build.

## G7/G8: depth for things not in the plan (measured)

`depth.ts` and `depth.worker.ts` run Depth Anything V2 Small (Apache 2.0, ONNX, 27 MB) in a Web
Worker. The model's relative depth is fitted to the visible floor, whose distance the solved camera
knows (robust least squares; refused if the floor does not follow one line). `depth.test.ts` checks the
fit on synthetic depth with noise and outliers (scale within 2 %), that a map unrelated to the floor is
refused, and that isolated noisy cells do not punch holes into new furniture.

In the browser (headless Chromium, no GPU), depth was ready 2.8 s after the first photo was shown,
including the first model download from the app's own server (about 3 s in the latest run), and the fit
held on all four sample photos. Opening the side-by-side view costs one layout task of 70–120 ms with or without the model (measured with
the model blocked); while depth runs after that, there was no main-thread task over 50 ms. In the entry photo, a new side
table at 270, 180 cm behind the real desk chair (not confirmed by the plan) had 704 depth cells
hidden by the chair (`docs/screenshots/photo-alignment/depth-behind-chair.png`). Dragging with depth
on at 4× CPU slowdown: p95 16.8 ms, no long tasks.

How well depth separates objects was judged on these screenshots only; there is no pixel-level
ground truth for occlusion.

## Empty room photographed from the door and the window (2 Dec, measured)

Luis supplied two listing photos of an empty room (4.27 × 3.43 m, about 14 m², window about
1.30 m wide). The test went through the real app with Playwright: the room was entered in Plan
(343 × 427 cm, window and radiator on the top wall, door on the bottom wall, and a 66 × 21 cm wall
pillar entered as an obstacle reaching the ceiling), the photos were uploaded and each was aligned
with six marks read from 5× crops. Plan positions and the 258 cm ceiling are estimates from a joint
fit of both photos, not tape measurements. The photos are not in the repository. The marks and plan
are in `alignment.test.ts` as a regression case.

| | before | after |
|---|---|---|
| Window view camera (photographer in the doorway, both jambs visible) | 81 cm behind the door wall, 182 cm high, "good" (2.6 px) | in the doorway (30 cm out), 151 cm high, "good" (3.1 px) + far-marks note |
| Door view camera (photographer at the window) | 18 cm behind the window wall, "good" (1.0 px) | at the window wall, "good" (0.9 px) + far-marks note |
| Floor points vs a fit that also matches the side-wall floor lines, window view | up to 43 cm apart | up to 26 cm apart |
| Same, door view | up to 21 cm | up to 12 cm |
| Desk at the window wall with depth on | front legs and contact shadow erased (307 px differ from the no-depth render) | drawn as without depth (1 px differs) |

The comparison fit is not ground truth either: in a view straight down a box-shaped room, the lens
and the camera distance are poorly determined by any of the visible points and lines, which is why
the photo now says so. Supporting marks along wall–floor edges, or a focal-length hint, would be the
next step. Moving the KALLAX shelf in the window view moved it to the same plan position in the door
view and in 2D; no page errors.

The G6 drag check (p95 ≤ 16.7 ms at 4× CPU slowdown) passed in 1 of 3 runs both on the previous
commit and with these changes (p95 16.8–50 ms) on the same container, so it is load-sensitive there;
`results/e2e.json` keeps the latest run as it came out.

## Not covered

- **G4 automatic calibration** (no marks at all) is not implemented. Photos are aligned with marks:
  shipped marks for the sample photos, or the user's own via *Align photo*.
- **Without depth**, existing furniture hides new pieces only through simplified plan shapes (beds up
  to 50 cm, tables as top and legs), so a headboard does not hide what stands behind it.
- **Occlusion accuracy.** Depth edges follow the model at 294 × 392 cells, so thin parts (chair legs)
  objects within about 10 cm (or 8 %) of a new piece's depth, and objects less than 12 % nearer than the
  wall or floor right behind them, do not hide it.
- **G3c real-world accuracy** needs a room measured with a tape and photographed by the team. It
  should become the held-out test set.
- Real users have not tried alignment yet.

## Reproduce

```bash
uv run python eval/photo-alignment/reconstruct.py --out eval/photo-alignment/results/reconstruction-all.json
```
(add `--exclude window` and so on for the leave-one-out files; about one minute each)

```bash
cd web && EVAL_OUT=../eval/photo-alignment/results/g3.json npx vitest run src/pages/furnish/photo/evaluation.test.ts
```

```bash
npm --prefix web run build && python3 .agents/skills/webapp-testing/scripts/with_server.py --server "npm --prefix web run preview -- --port 4173 --strictPort" --port 4173 -- node eval/photo-alignment/e2e.cjs http://localhost:4173
```
The last command needs Node Playwright with Chromium, which is not a repository dependency.
