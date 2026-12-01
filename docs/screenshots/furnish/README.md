# Furnish workspace — UI PR 6

Real browser captures from 2026-12-01, stacked on Picks PR #14.

- [Desktop](desktop.png): the Plan editor reused for Furnish, the mock palette,
  selected mock furniture and mock shopping cart. Browser viewport: 1024 × 768.
- [Photos](photos.png): source photo 2 of 4, with Previous/Next and photo counter.
- [Rejected rotation](rejected-rotation.png): invalid mock-desk rotation is rejected,
  with an error above the workspace and the original dimensions preserved.

The shared browser did not honour `setViewportSize`; mobile was checked in an
iframe instead. Its content width and scroll width both measured 375 px
(scrollbar included in frame width); the toolbar's client and scroll widths
both measured 337 px. The iframe screenshot did not capture scrolled content
reliably, so no mobile screenshot is included. These are engineering checks,
not real-user UAT. Views are
unverified drafts. Catalogue, agent, solver, cart totals and furnished photo
rendering are not connected. Photo/2D mapping belongs to the backend and is
deliberately absent here.
