# Review evidence

Captured 2026-12-03 in headless Edge through the real application flow at 1440 x 800
and 390 x 844. Three explicit mock products were added in Furnish: LAGKAPTEN / ADILS,
VADEHAVET and TRAPPEDAL. These are development screenshots, not user-test evidence.

- [Desktop](review-desktop.png): integrated PDF action and totals, existing view icons,
  Seller heading, one Back button and no Before you order block.
- [Mobile](review-mobile.png): stacked totals/download footer; the shopping table scrolls
  inside its panel. No horizontal page overflow.

Both PDF actions produced direct downloads. Independently parsed each downloaded PDF:
one A4 page, all three products and dimensions, subtotal EUR 288.80, delivery EUR 24.90,
total EUR 313.70. Inspected the rendered page, including furniture art and product images.
PDFs use review-only sample estimates and do not establish verified fit or live prices.

Final captures include Furnish base 66e730f and its shared fictional product prices.

Footer regression (2026-12-03): reproduced overlap with the old fixed-height root rule.
Verified normal document flow at 1440x800, 1366x768, 2048x850, 1440x600, 1440x900
and 1440x901; footer top is below Review bottom in every case. Updated captures also
show the upper export beside Back in the shared action row.
