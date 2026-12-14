# Accepted minimal beta catalogue policy

**29 November 2026: accepted by Nam Tran for the local engineering beta.** Nam answered
both proposed approval questions affirmatively and delegated the session work with:
“for this session I authorise you for everything in AGENTS.md”. Codex records that session
decision here; the repository instructions are unchanged. This delegation supports the
ongoing subgroup A task, including the separate anonymous-cart quotation investigation.
It supplies no retailer facts, product review or physical test results.

The initially accepted choices below are historical. The later access and freshness
extensions at the end of this record describe the current [typed policy](beta-policy.json),
`beta_catalogue_policy_v1`.

| Choice | Accepted value and scope |
| --- | --- |
| Price freshness | At most 24 hours from the source observation; any earlier price expiry still applies. |
| Destination availability | At most 6 hours from the provider response timestamp; capture time cannot renew cached stock. |
| Delivery freshness | At most 24 hours from the applicable sourced service/fee observation. |
| Attribute vocabulary | The existing 24 literal colour, finish and construction tokens from the [source-attribute review](style-review-2026-11-28.md). These are not inferred interior-style labels. |
| Fixed-chair allowance | Rear `max(ceil(complete assembled depth), 60 cm)` under `fixed_chair_straight_pullback_v1`, for source-reviewed fixed construction and straight rear movement only. |
| Complete fixed-bed allowance | 80 cm at both configured long approach sides under `fixed_bed_long_side_approach_v1`, for the exact fixed frame/base/mattress recipe. |

The use allowances remain **provisional engineering assumptions without physical validation**.
They do not certify ergonomics, accessibility, desk/chair pairing or human headroom.
Source-reviewed mechanical construction, complete side evidence and individual product review
remain necessary. The separate room `CheckPolicy` is not selected by this catalogue decision.

Only the chair and bed rules are accepted here. The fixed-storage 60 cm and stopped-drawer
rules in the extended draft remain proposals. Neither historical draft file was changed.
This policy does not approve any furniture, assembly, delivery tariff or unknown measurement.

## Recorded assertion and validation

The approval records Nam Tran's explicit session decision, entered by Codex at
**2026-11-29 11:51:01.865370 UTC**. This is the recording timestamp, not a claimed timestamp
of an independent physical or document-inspection session. The real `review_hash` binds it to:

`sha256:45c5240e73bfc7b0e1584667babb630a5cdea4ad02b368415314e91d4f415afd`

Shared-model parsing and hash round-trip validation passed. At that same instant, the real
compiler assessed TORALD 90493955, HAUGA 30576717 and the complete NEIDEN 40395245 recipe
for postcode 80331 with no delivery rules supplied. There were **no policy review issues**.
HAUGA derived 60 cm at the rear; NEIDEN derived 80 cm on both long sides; both remained
marked `assumed`. All three products remained ineligible and released no solver snapshot.
Their separate product reviews, applicable delivery references and current stock observations
were still missing or stale, including both embedded bed components. This successful policy
check is not a successful real purchasing-plan result.

The historical drafts retain these byte hashes:

| File | SHA-256 |
| --- | --- |
| `draft-beta-policy.json` | `69bfb523161ec9ad90d7459f5e43a313fc0653294a388e23d69b072788531017` |
| `draft-extended-use-policy.json` | `a7fb227054cc3d00c83a2178ba4dbeff984fa4520787051ab2347b6d1c603688` |

No runtime, schema or candidate changes were needed for this acceptance. No provider call,
cart action, physical study or held-out evaluation was performed by this policy task.

## Later one-person access extension — 29 November 2026

Nam subsequently accepted an explicit one-person choice of either long side with 80 cm
access, permitting the unused long side against a wall. Two-person/default use retains
both sides. The [profile implementation and dated review](bed-access-profiles-2026-11-29.md)
add `single_left` and `single_right` as reviewed policy/product capabilities. The current
policy therefore has a new content hash; the original assertion above remains historical.
Source dates and the 80 cm allowance were not renewed or changed. This extension does
not approve storage/drawer assumptions or physical usability.

## Temporary 30-day demo freshness — 29 November 2026

Nam requested a one-month freshness limit for all items for the local demo. One month is
recorded as **30 days (720 hours)** for price, destination-stock and delivery observations,
including all required bed components. This supersedes the original 24 h / 6 h / 24 h
windows in both the minimal and expanded reviewed beta catalogues. It tolerates older
observations for demonstration; it does not claim that stock or prices were checked again.
Explicit earlier price expiry, missing evidence, product reviews, postcode and exact-basket
restrictions remain enforced. Revisit this temporary tolerance before production use.

Codex recorded this configuration decision under Nam's session delegation at
**2026-11-29 15:40:56.973355 UTC**, with policy content hash
`sha256:9c7060dedfe1e8d0a3aaaa1059b7a5da05a56e182d082325d4c80b7d7907230b`.
Product records, component records, delivery quotes and their original source/review dates
are unchanged. The current snapshots are:

- Minimal: `sha256:18e62f632fa5f8ce458eba789ac7793fb4d34c56ac3b91fd3f40cd08e08d3dbd`.
- Expanded: `sha256:9090734c90a68d565f6c7b18e9c286233b5c2f36be336d67f98ed0de7a933917`.

All 3 minimal and all 20 expanded selections passed current-time eligibility. The earliest
required deadline is now **29 December 2026 at 11:54:49.928512 UTC** in both files. Historical
source-review and solve evidence remains bound to its original snapshots and policy.

Follow-up checks: 261 existing catalogue regressions passed. Nine targeted price/stock/delivery
probes accepted the exact 30-day boundary and rejected one microsecond beyond it. Both real
catalogues passed their earliest-deadline checks and released no items after all evidence
expired. Exact quote resolution still accepted 18 full baskets and rejected 270 unsupported
combinations. The separate demo passed 107 API tests, 24 Node checks and 19 live Chrome
assertions, including a verified €243.99 real basket under the new policy. These remain
software checks with authored room inputs, not a fresh retailer observation or human UAT.
