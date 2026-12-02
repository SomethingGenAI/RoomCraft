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

## Studio refinement

The studio captures below are real browser evidence from 2026-12-01, following
Dennis's supplied Furnish Studio HTML. Earlier captures above document the
previous iteration.

- [Studio](studio-v2.png): integrated AI Assistant, shared Plan canvas and product cards.
- [Adjustment](studio-adjustment.png): selected mock desk, shared measurement labels
  and inline rotation controls after a valid edit.
- [Conflict](studio-conflict.png): rejected overlapping desk move, visible warning and
  affected furniture highlighted in red; saved placement remains unchanged.
- [Side by side](studio-side-by-side.png): original source photo beside the editable room.
- [Laptop](studio-mac.png): a 1512 by 829 px iframe, scaled to 62% for capture.
  Document width 1497 px, height 829 px; workspace height 590 px.
- [Mobile](studio-mobile.png): a 390 by 844 px iframe viewport, scaled to 80% for
  capture. Content and scroll widths both 375 px; vertical scrolling is expected.

Native captures use a 1024 by 768 px browser viewport. The browser did not honour
viewport resizing, so additional responsive checks used fixed-size iframes.
A 1366 by 650 px frame had document width 1351 px and height 650 px; the adjustment
panel had no internal overflow. Scaled iframe screenshots are visual evidence,
not full-resolution device emulation or complete mobile-page captures.

Browser checks exercised native product drops into the chat, room and photo;
wall snapping; rejected overlapping edits; source-photo browsing; and image
loading. Photo drops display only a pending product request and retain the original
image. No furnished-photo projection exists. All products/finishes and assistant
replies are mocks, all room views remain unverified, and these checks are not UAT.