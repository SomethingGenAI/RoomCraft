# Catalogue policy review for the local beta

**Historical proposal:** Nam accepted the minimal chair/bed policy on 29 November; see
[the acceptance record](beta-policy-acceptance.md). The original draft remains unchanged.


**Proposed, 29 November 2026; not approved.** The typed
[draft policy](draft-beta-policy.json) makes the remaining policy choices explicit. It
does not alter candidates, supply delivery terms or approve any product. Review owners:
Nam/Luis (A), with Ishani (B) for the attribute vocabulary and application contract.

| Decision | Concrete proposal | Rationale and limit |
| --- | --- | --- |
| Price freshness | Maximum 24 hours from the source observation. | An operational beta limit, not a retailer guarantee. An earlier explicit sale expiry still wins. |
| Destination availability | Maximum 6 hours from the provider's response timestamp. | Stock changes more often than dimensions. A cached response does not get a new age, and available does not mean reserved. |
| Delivery terms | Maximum 24 hours from the sourced service/fee observation. | Recheck the exact destination and supported order conditions. A recent generic price table alone is not an order quote. |
| Catalogue tags | The 24 sourced colour/finish/construction tokens in the existing [attribute review](style-review-2026-11-28.md). | Use the current style_tags field for these literal visual attributes in the beta, with source provenance. They do not mean cozy, Scandinavian or any other inferred interior style; Gemini image/text similarity handles such retrieval separately. |
| Fixed-chair use allowance | Rear max(ceil(assembled depth), 60 cm), only for reviewed fixed chairs. | Reuse the existing [draft heuristic](draft-fixed-chair-heuristic.json). It represents straight rear translation by one user, not a manufacturer measurement or ergonomic/accessibility certification. |

The time limits are proposed engineering choices. They are not measured retailer update
intervals. Tightening them can reduce available selections; exceeding a limit excludes
the record rather than silently reusing it. No recurring network job or automatic review
is enabled by this document. The repeatable [operator refresh](refresh.md) remains separate.

The fixed-chair rule has a documented geometric interpretation and research comparison,
but **no physical validation yet**. Its validation_evidence URLs are background sources,
not an endorsement of the formula. The [clearance research](clearance-heuristics.md)
states the actual source measurements and the additional tape-out tasks. Approval should
mean acceptance of this explicit provisional assumption, not a claim that a person tested it.

The draft contains no generic shortcut for drawers, recliners, folding furniture,
wall-anchor gaps or assembly motion. Those require their own evidence. A known fixed
construction can establish zero mechanical extension; it cannot establish zero human
approach space. This draft also does not choose the separate room CheckPolicy values
(walkway width, window/radiator reservation or other geometry settings).

## First real selection and its remaining evidence

The researched selection is one TORALD desk, one HAUGA grey chair, and a bed made from
one NEIDEN frame, one LURÖY base and one ÅGOTNES mattress. The dated goods subtotal is
**EUR 184.99 before delivery**. All five articles have exact postcode-80331 home-delivery
observations; the three furniture candidates and two separate components remain unapproved.
See [fulfilment evidence](minimal-selection-fulfilment-2026-11-28.md).

| Record | Evidence already available | What still prevents release |
| --- | --- | --- |
| TORALD 90493955 | Exact size/price/image, complete fixed construction, front orientation, source-backed no-motion interpretation, postcode observation. | Applicable delivery service/fee, selected tags, accepted policy and content-bound product review. Seated ergonomics are unmeasured. |
| HAUGA 30576717 | Exact size/price/image, complete fixed construction, front orientation, explicit draft rear-use rule, postcode observation. | Same commerce/tag/review gaps; acceptance and physical validation of the use assumption are separate. |
| NEIDEN + LURÖY + ÅGOTNES | [Recipe now stored](neiden-assembly-integration-2026-11-29.md), EUR 135 parts subtotal, conservative 94 × 205 × 79 cm full envelope, fixed construction, source manuals, package data and postcode observations. A later [extended-policy proposal](extended-use-policy-review.md) supplies 80 cm on both long access sides. | Accept or revise that proposed configuration/use policy, confirm delivery terms for all three purchases, tags and content-bound review. The 79 cm bound is not a measured sleeping-surface height. |

The published kerbside weight/volume/length ceilings pass for all five packages. This does
not confirm the offered service or payable fee. Permission to inspect a separate anonymous
cart has been requested; no cart or order action has occurred. No fee should be filled from
the headline table merely to make the records pass.

## Validation and next action

The draft validates as the existing CataloguePolicy: 24 tokens, one named heuristic and
approval=null. At 23:21 UTC on 28 November, the real validator assessed all 106 current
candidates against it for postcode 80331 and released **zero snapshots**. Every product
still lacked a delivery rule, selected production tags and product/policy approval; other
source gaps remained explicit. The exact diagnostic and input hashes are retained locally:
`artifacts/catalogue-review/beta-policy-audit-20261128T232127907788Z.json`.

That is a dated assessment under a proposal, not an accepted production policy or current
stock guarantee. Subsequent source curation can reduce metadata gaps without approving the
policy. Review the five policy rows above and the remaining product evidence independently;
a blanket policy approval must not silently approve all 106 products. Record accepted choices
in docs/decisions.md, then bind actual review assertions to the exact resulting content hashes.
