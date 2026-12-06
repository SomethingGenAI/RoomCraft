# Local furniture data

This branch uses the existing application screens with locally available furniture. Set VITE_LOCAL_CATALOGUE=false to use the unchanged live API adapters. Tests use the live adapters by default; local hook tests exercise the local path explicitly.

products.json contains 33 exact finish records; sources.json records acquisition dates, retailer URLs, current or historical source prices, dimensions and image origin. IKEA and JYSK pages were fetched on 6 December 2026. The mömax FELIA request returned HTTP 403; its existing reference photograph and historical mock values are retained without a current-source claim. Clearance, delivery quotes and human/photo-use review are missing, so these records must never be published as solver-eligible catalogue data.

Each product has a local photograph and a dedicated SVG under ../../public/furniture/products/. The SVGs are original top-view interpretations of individual product construction and finishes, following Design V2's restrained strokes, physical proportions and neutral materials. They are illustrative, not technical drawings. Images retain retailer copyright; no photo permission is asserted.

The local furniture controller retains editable drafts, colour choices and pins without paid API calls. It never constructs a verification certificate. Existing live verification and Review/export guards remain intact.
