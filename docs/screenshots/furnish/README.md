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
## Chat and controls simplification

Latest follow-up captures, 2026-12-01:

- [Chat and In plan on laptop](studio-chat-mac.png): 1512 by 829 px iframe,
  cropped to the frame and scaled to 62%. Plan 1 and Furnish both measured
  1156 px wide with a 170.5 px left offset. Document scroll width was 1497 px;
  page height matched the 829 px viewport. No adjustment form or draft footer.
- [Photo toolbar](studio-photo-tools.png): native 1024 by 768 px view with the
  complete toolbar retained above the original photo and chat bubbles beside it.

At the native 1024 px viewport, Plan 1 and Furnish both measured 928.28 px wide
with a 40.36 px left offset. Photo switching preserved the toolbar's exact
431.28 by 79 px bounds. Browser verified image zoom to 115%, image panning by
30/20 px, room-to-chat pointer transfer, and inline removal confirmation/cancel.
The browser initially started a native canvas image drag; preventing that native
drag preserves pointer capture and the room-to-chat handoff. Assistant replies
remain scripted, photo mapping is absent, and no real-user UAT is claimed.
At the native 1024 by 768 px viewport, after the final error-overlay change, the right rotation button retained exactly the same x/y position (755.64/354.17 px) before and after a rejected rotation.


[Rejected move restored](rejected-move-restored.png), 2026-12-02: the saved valid layout has no stale red overlay after a rejected overlap. Native preview had 5,611 red pixels; restored layout had zero using the test's red-pixel threshold. The rejection text remains visible. A rejected addition also left zero red pixels.
