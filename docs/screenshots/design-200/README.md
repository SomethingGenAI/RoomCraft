# 200 furniture design studies

Four independently developed SVG drawing systems, with 50 designs each. Every design has a complete illustrative room and a separate sheet showing the furniture individually. These replace the rejected earlier twenty studies in the current branch; the intermediate fifty-study collection is not included. The user's preferred original references 05 and 08 are retained separately in the gallery source assets.

- Series A: 001–050
- Series B: 051–100
- Series C: 101–150
- Series D: 151–200

Open `/design-studies/index.html` on the frontend server. Filter by series, search by name or number, and switch between **Complete room** and **Every piece**. Each SVG is downloadable.

The PNGs in `rooms/` and `furniture/` are actual browser captures of those SVGs at 1024 × 768. Capture URLs use `?id=001&view=room&capture=1` or `view=furniture`. The illustrations are visual studies, not solver-verified furnishing plans, measured catalogue products or photographs. No design is automatically applied to the live room editor.

Reproduce the vector assets with `python tools/design-studies/build.py`. The build validates all 200 consecutive IDs and 400 self-contained, distinct SVG outputs. Generator source is in [tools/design-studies](../../../tools/design-studies/).

Validation: SVG build/validation, frontend production build, frontend lint, generator Ruff/format checks, gallery browser checks and screenshot dimension checks. Sample artwork was visually inspected, including a corrected floor-pattern fill defect in series A. Earlier full frontend tests encountered timeouts/worker-start errors; the subsequent reduced-worker run and backend run did not produce completed results. No full-suite pass is claimed for this artwork collection.
