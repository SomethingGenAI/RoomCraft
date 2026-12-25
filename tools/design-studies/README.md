# Material and form studies

Two hundred original SVG design directions, generated with Python's standard library by four independently developed drawing systems. The rejected first twenty studies have been removed from the current tree. This collection starts a new numbering sequence, 001–200. The subsequent rejected fifty-study collection is replaced too; only the user's preferred reference 05 and desk reference 08 remain under `references/`.

Run from the repository root:

```sh
python tools/design-studies/build.py
python tools/design-studies/build.py --validate-only
```

The four generators write their own assets and manifests under `web/public/design-studies/`. The build script combines the manifests and checks the IDs, unique outputs, XML structure, SVG ID uniqueness and self-contained assets.

With the normal frontend development server running, open `/design-studies/index.html` for the gallery. Each direction includes a complete furnished room and a separate furniture sheet. SVGs can be downloaded directly. `?id=001&view=room&capture=1` is the fixed-composition screenshot view; `view=furniture` shows every piece separately. Four series filters and a name/number search make all 200 directions browsable.

These are visual review studies. Their room arrangements are illustrative, not solver outputs; they must not be presented as verified plans or used as product dimensions. No selected study is automatically applied to the active editor. The generator code and original vector drawings are included so a chosen direction can be developed further.

## Selected favorites

The gallery also exposes the user-selected 25 favorites at `?filter=favorites`, preserving their original IDs. Previous/next navigation stays inside that selection. Requested regular desks replace sculptural ones in 008, 012, 015, 018, 019, 020, 029, 042, 043, 092, 160 and 167. Desks in 134 and 149 are scaled to 80 percent in both views. The requested rotation in 154 is pending clarification and has not been applied.
