# Furnish list containment regression

Date: 2026-12-03. Preview: http://127.0.0.1:5202/.

## Reproduction

At 1440 x 900, the original 16-product Add to plan list expanded the workspace to 2723.39 px and the document to 2963 px, despite overflow:auto on the list. The compact laptop media rule replaced the bounded workspace height with 100% inside an indefinite-height parent. The list therefore had no effective height limit.

## Fix

Keep the explicit viewport-based desktop workspace height and a minmax(0,1fr) grid row. Clip overflow at the three workspace panels; tabs/filters do not shrink. Product lists own their scrolling and contain overscroll. Tablet/mobile layouts use fixed row heights so adding entries cannot expand their stacked panels.

## Browser checks

Both Add to plan and In plan were exercised with 1, 16, 60, 100 and 200 full-size cards at nine viewport sizes (1512x982, 1440x900, 1366x768, 1024x700, 1000x600, 999x900, 768x900, 650x900, 390x844): 90 CSS containment cases. These stress cases temporarily cloned rendered cards, restored original DOM nodes afterwards, and checked document/workspace/canvas heights, internal scroll range, last-card visibility and horizontal overflow.

Every count at a given viewport retained identical document/workspace/canvas/list heights. The last card remained fully reachable; no horizontal page overflow was found. Mobile pages stack panels vertically, but their height no longer grows with the number of cards.

| Viewport | Document height, 1 or 200 cards | Workspace height | Add to plan list height | In plan list height |
| --- | ---: | ---: | ---: | ---: |
| 1440x900 | 900 | 640 | 439 | 556 |
| 1366x768 | 768 | 520 | 319 | 436 |
| 1024x700 | 714 | 520 | 319 | 436 |
| 390x844 | 2051 | 1540 | 318 | 435 |

A separate real React rendering check temporarily expanded the in-memory mock product array to 60, 100 and 200 unique products and used the actual search control to render them. At 1440x900 all three retained document height 900, workspace height 640 and list height 439. The 200-product list scrolled internally by 30,899 px. Original mock fixtures were restored; no additional production products were added.

Component regressions render 60/100/200 distinct In plan mock records and verify that the final record remains keyboard-selectable and sends the correct removal ID. This is a panel-only stress fixture, not a claim that 200 desks fit a room.

## Checks

Build, lint and all 162 frontend tests passed. Settings JSON parsing and whitespace checked. No backend changes, backend checks or real-user UAT.
