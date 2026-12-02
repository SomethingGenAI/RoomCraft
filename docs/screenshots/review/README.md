# Review evidence

Captured 2026-12-03 in headless Edge through the real application flow at 1440 x 1100
and 390 x 844. Three explicit mock products were added in Furnish: LAGKAPTEN / ADILS,
VADEHAVET and TRAPPEDAL. These are development screenshots, not user-test evidence.

- [Desktop](review-desktop.png): integrated PDF action and totals, existing view icons,
  Seller heading, one Back button and no Before you order block.
- [Mobile](review-mobile.png): stacked totals/download footer; the shopping table scrolls
  inside its panel. No horizontal page overflow.

Both PDF actions produced direct downloads. Independently parsed each downloaded PDF:
one A4 page, all three products and dimensions, subtotal EUR 268.99, delivery EUR 24.90,
total EUR 293.89. Inspected the rendered page, including furniture art and product images.
PDFs use review-only sample estimates and do not establish verified fit or live prices.
