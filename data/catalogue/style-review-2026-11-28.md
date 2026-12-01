# Draft catalogue attribute vocabulary — 28 November 2026

**Review draft for 106 exact variants (99 IKEA Germany, 7 JYSK Germany).** All 106 have
candidate source attributes across 24 tokens. No production product, policy or style tag was
changed or approved. [The evidence mapping](style-review-2026-11-28.json) binds each current
candidate, cached page, receipt, exact variant and retained field to hashes.

The recommendation is to keep **sourced colour/finish attributes** separate from subjective
style. Existing Gemini vectors already retrieve against language such as “cozy”; a white
finish does not establish minimalism, wood does not establish Scandinavian style, and retailer
origin is not style evidence. No ranking framework, embedding or model call is supplied.

## Proposed policy and promotion boundary

1. Preserve exact variant words. Prefer specific title colours over broader retailer filter
   colours; use an explicit structured colour when the title has no recognized colour.
   Retain differences in precision or component scope for review.
2. Normalize only stated visual labels: explicit colour, wood-effect surface, veneer, frosted
   glass, stained/lasiert finish and upholstered construction. Veneer/effect never means solid
   wood. Multiple colours reproduce seller labels; no proportions or component allocation are
   measured. These are attributed source claims, not a visual assessment.
3. Retain broad material statements separately. “Holz (inkl. Verbundmaterial)” does not
   distinguish timber from board; “Massivholz, Holzfurnier” does not mean the entire product
   is solid wood. Hidden component materials do not establish dominant visible style.
4. Where title/filter colour scope remains ambiguous, withhold colour proposals. Unknown
   material/colour remains unknown; do not force every product into a palette.
5. Any future AI-inferred style needs a separate namespace, actual method/model or reviewer,
   exact input/image hashes, reason, date and pending review. **This task assigns none and
   claims no visual image assessment.** A retailer's subjective phrase would remain an
   attributed claim, not objective style or measured user preference.
6. Nam/Luis (A) and Ishani (B) should review the vocabulary and decide whether these source
   attributes belong in the existing policy's style_tags field or need a later separate
   contract. This JSON is not import-ready CataloguePolicy, approval or a schema change.
   It removes no dimensions, installation, stock, delivery, cost or fit gate.

## What was checked

All 106 cached page hashes match acquisition receipts; receipt/final URLs, exact variant IDs
and titles match candidates. There are 68 structured colour fields and 59 structured material
fields. Others use explicit title attributes or retain unknowns. Every proposed tag references
retained exact fields. Candidate hashes before/after extraction match; candidates and vectors
are unchanged.

Only exact matching Product JSON-LD name, colour and material fields are retained. Short JYSK
Product descriptions establish decor foil. Customer reviews, ratings, navigation,
recommendations and generic room imagery are excluded. Some IKEA pages repeat their material
sections; this task does not infer component composition from those ambiguous blocks. Existing
material JSON-LD can be broad and is retained with that limitation.

Original source dates remain unchanged by this offline read. Image URLs/hashes reference
existing candidates; visually_reviewed_in_this_task is false for all 106. No acquisition,
paid call, DB write or deployment occurred. Hashes prove byte identity, not source truth,
current availability or human approval.

## Vocabulary for review

Counts describe this mapping, not approved catalogue coverage. Tokens follow the existing
lowercase ID syntax; adoption remains a team decision.

| Token | Products | Meaning / limit |
| --- | ---: | --- |
| appearance_ash_effect | 1 | Literal ash-imitation wording; no ash material claim. |
| appearance_oak_effect | 9 | Literal oak-imitation/effect wording; no solid oak claim. |
| appearance_oak_named_decor_foil | 3 | Retailer oak variant name plus explicit decor-foil description; no oak-wood claim. |
| appearance_walnut_effect | 6 | Literal walnut-imitation wording. |
| colour_anthracite | 2 | Explicit source colour; no measured coverage, component allocation or subjective style. |
| colour_beige | 11 | Explicit source colour; no measured coverage, component allocation or subjective style. |
| colour_black | 19 | Explicit source colour; no measured coverage, component allocation or subjective style. |
| colour_black_brown | 4 | Explicit source colour; no measured coverage, component allocation or subjective style. |
| colour_blue | 4 | Explicit source colour; no measured coverage, component allocation or subjective style. |
| colour_brown | 12 | Explicit source colour; no measured coverage, component allocation or subjective style. |
| colour_dark_grey | 6 | Explicit source colour; no measured coverage, component allocation or subjective style. |
| colour_green | 1 | Explicit source colour; no measured coverage, component allocation or subjective style. |
| colour_grey | 10 | Explicit source colour; no measured coverage, component allocation or subjective style. |
| colour_grey_beige | 1 | Explicit source colour; no measured coverage, component allocation or subjective style. |
| colour_grey_green | 2 | Explicit source colour; no measured coverage, component allocation or subjective style. |
| colour_light_brown | 6 | Explicit source colour; no measured coverage, component allocation or subjective style. |
| colour_light_grey | 1 | Explicit source colour; no measured coverage, component allocation or subjective style. |
| colour_white | 35 | Explicit source colour; no measured coverage, component allocation or subjective style. |
| construction_upholstered | 4 | Explicit retailer upholstery label; no composition or comfort inferred. |
| finish_lasiert | 5 | Retain the German retailer finish term without assuming a coating recipe. |
| finish_stained | 3 | Literal stained finish; no colour or wood species inferred. |
| surface_birch_veneer | 2 | Explicit birch veneer; no solid birch or whole-product composition claim. |
| surface_frosted_glass | 1 | A frosted-glass surface is explicitly named; extent is unspecified. |
| surface_oak_veneer | 2 | Explicit oak veneer; no solid oak or whole-product composition claim. |


The German lasiert term is retained without inventing a coating recipe. The abbreviation wlas
stays unexpanded; it does not automatically add white/whitewashed tags. JYSK oak-named variants
explicitly describe Dekorfolie, so their token says **oak-named decor foil**, not oak timber.

## Source differences and gaps

Twelve records flag title/filter differences, usually finer tones (dark grey vs grey), compound
colours (black-brown vs brown/black filters), or multi-part scope. Original values remain side
by side. The KALLAX/LAGKAPTEN combination ikea_59481667 has a white/oak-effect title and beige
structured filter: **colour proposals are withheld** pending component-scope review. Its
explicit oak-effect appearance remains a candidate.

Four further products have no explicit normalized colour: TONSTAD oak veneer ikea_30538198,
MICKE oak-effect/wlas ikea_60484764 and ikea_80484763, and oak-named KNABSTRUP jysk_3630134.
Their surface proposals do not imply a measured colour.

| Review gap | Count |
| --- | ---: |
| Structured colour absent; title evidence retained | 38 |
| Structured material absent | 47 |
| No explicit normalized colour | 4 |
| Additional combination with colour proposals withheld | 1 |
| Title/filter colour differences | 12 |
| Subjective styles assigned / images visually assessed in this task | 0 / 0 |
| Product or policy approvals supplied | 0 |

## Exact-variant review index

Every row is pending review. “Colour review” flags a source precision/scope difference, not
proof that either source is wrong. The linked candidate is unchanged. Raw words, locators,
hashes, gaps and empty AI-style lists are in the JSON.

| Exact candidate / title | Proposed source attributes | Extra review flag |
| --- | --- | --- |
| [ikea_00263850](candidates/ikea_00263850.json) — BILLY Bücherregal - weiß 80x28x202 cm | colour_white | — |
| [ikea_00309235](candidates/ikea_00309235.json) — KULLEN Kommode mit 6 Schubladen - schwarzbraun 140x40x72 cm | colour_black_brown | Colour review |
| [ikea_00441758](candidates/ikea_00441758.json) — KLEPPSTAD Kleiderschrank mit 3 Türen - weiß 117x55x176 cm | colour_white | — |
| [ikea_00457235](candidates/ikea_00457235.json) — LISABO Stuhl - Esche | colour_beige | — |
| [ikea_00571245](candidates/ikea_00571245.json) — SLATTUM Bettgestell, gepolstert - Vissle dunkelgrau 140x200 cm | colour_dark_grey, construction_upholstered | Colour review |
| [ikea_00582442](candidates/ikea_00582442.json) — KALLAX Schreibtisch - schwarzbraun 111x39 cm | colour_black_brown | — |
| [ikea_00590480](candidates/ikea_00590480.json) — PINNTORP Stuhl - hellbraun lasiert/Kiefer | colour_light_brown, finish_lasiert | Colour review |
| [ikea_00609903](candidates/ikea_00609903.json) — GULLABERG Kleiderschrank - grau 128x64x201 cm | colour_grey | — |
| [ikea_00635167](candidates/ikea_00635167.json) — PINNTORP Stuhl - schwarz lasiert/Kiefer | colour_black, finish_lasiert | — |
| [ikea_10508625](candidates/ikea_10508625.json) — BILLY Bücherregal - braun Nussbaumnachbildung 40x28x106 cm | colour_brown, appearance_walnut_effect | — |
| [ikea_10508932](candidates/ikea_10508932.json) — BILLY Bücherregal - Eichenachbildung 80x28x202 cm | colour_brown, colour_beige, appearance_oak_effect | — |
| [ikea_10571532](candidates/ikea_10571532.json) — UTESPELARE Gamingschreibtisch - Eschenachbildung/grau 160x80 cm | colour_grey, appearance_ash_effect | — |
| [ikea_10576718](candidates/ikea_10576718.json) — HAUGA Stuhl - weiß | colour_white | — |
| [ikea_10588801](candidates/ikea_10588801.json) — MARKUS Drehstuhl - Vissle dunkelgrau Groß | colour_dark_grey | — |
| [ikea_10605424](candidates/ikea_10605424.json) — SANDSBERG Stuhl - weiß | colour_white | — |
| [ikea_19175976](candidates/ikea_19175976.json) — MALM Bettgestell hoch mit 2 Schubkästen - weiß/Luröy 140x200 cm | colour_white | — |
| [ikea_19445469](candidates/ikea_19445469.json) — LOBERGET / MALSKÄR Drehstuhl - weiß | colour_white | — |
| [ikea_19564339](candidates/ikea_19564339.json) — TÄRNKULLEN Bettgestell, gepolstert - Tibbleby beige/grau/Luröy 140x200 cm | colour_grey, colour_beige, construction_upholstered | — |
| [ikea_19627247](candidates/ikea_19627247.json) — RAMNEFJÄLL Bettgestell, gepolstert - Idekulla beige/Luröy 160x200 cm | colour_beige, construction_upholstered | — |
| [ikea_20436713](candidates/ikea_20436713.json) — BAGGEBO Bücherregal - weiß 50x25x160 cm | colour_white | — |
| [ikea_20452294](candidates/ikea_20452294.json) — HEMNES Bücherregal - schwarzbraun/hellbraun 90x197 cm | colour_black_brown, colour_light_brown | Colour review |
| [ikea_20477379](candidates/ikea_20477379.json) — BILLY Bücherregal - Eichenachbildung 40x28x106 cm | colour_brown, colour_beige, appearance_oak_effect | — |
| [ikea_20520354](candidates/ikea_20520354.json) — SKRUVBY Bücherregal - schwarzblau 60x140 cm | colour_blue | — |
| [ikea_20522032](candidates/ikea_20522032.json) — STYRSPEL Gamingstuhl - dunkelgrau/grau | colour_dark_grey, colour_grey | — |
| [ikea_20538212](candidates/ikea_20538212.json) — TONSTAD Schreibtisch - braun gebeiztes Eichenfurnier 140x75 cm | colour_brown, surface_oak_veneer, finish_stained | — |
| [ikea_20593604](candidates/ikea_20593604.json) — RÅDMANSÖ Kommode mit 3 Schubladen - braun Nussbaumnachbildung 90x48x81 cm | colour_brown, appearance_walnut_effect | — |
| [ikea_20598606](candidates/ikea_20598606.json) — FÅGELFJÄLLET Kommode mit 4 Schubladen - dunkel graublau 82x51x101 cm | colour_blue | — |
| [ikea_20599352](candidates/ikea_20599352.json) — LASTARE Kommode mit 4 Schubladen - weiß 40x42x100 cm | colour_white | — |
| [ikea_20607154](candidates/ikea_20607154.json) — FÅGELFJÄLLET Bettgestell + Mittelbalken - elfenbeinweiß 140x200 cm | colour_white | — |
| [ikea_29481659](candidates/ikea_29481659.json) — KALLAX / LAGKAPTEN Schreibtischkombination - weiß 77x159x147 cm | colour_white | — |
| [ikea_30280004](candidates/ikea_30280004.json) — SKRUVSTA Drehstuhl - Vissle grau | colour_grey | — |
| [ikea_30508648](candidates/ikea_30508648.json) — BILLY Bücherregal - braun Nussbaumnachbildung 80x28x106 cm | colour_brown, appearance_walnut_effect | — |
| [ikea_30538198](candidates/ikea_30538198.json) — TONSTAD Schreibtisch - Eichenfurnier 140x75 cm | surface_oak_veneer | Colour unknown |
| [ikea_30571772](candidates/ikea_30571772.json) — STOREMOLLA Kommode mit 8 Schubladen - graubraun lasiert 171x50x91 cm | colour_brown, finish_lasiert | — |
| [ikea_30576717](candidates/ikea_30576717.json) — HAUGA Stuhl - grau | colour_grey | — |
| [ikea_30599479](candidates/ikea_30599479.json) — HAVSTA Kommode mit 6 Schubladen - graubeige 121x47x89 cm | colour_grey_beige | Colour review |
| [ikea_30602801](candidates/ikea_30602801.json) — BRIMNES Kommode mit 3 Schubladen - grau/Frostglas 78x46x95 cm | colour_grey, surface_frosted_glass | — |
| [ikea_30605423](candidates/ikea_30605423.json) — SANDSBERG Stuhl - schwarz | colour_black | — |
| [ikea_39501440](candidates/ikea_39501440.json) — PAX / BERGSBO Kleiderschrank - dunkelgrau/dunkelgrau 150x60x236 cm | colour_dark_grey | Colour review |
| [ikea_39525851](candidates/ikea_39525851.json) — MITTZON Schreibtisch - Birkenfurnier/weiß 120x60 cm | colour_white, surface_birch_veneer | — |
| [ikea_39626765](candidates/ikea_39626765.json) — STORKLINTA Bettgestell +2 -kästn/Mitba/Fedhzra - weiß/Luröy 140x200 cm | colour_white | — |
| [ikea_40277143](candidates/ikea_40277143.json) — GNEDBY Regal - weiß 202 cm | colour_white | — |
| [ikea_40301223](candidates/ikea_40301223.json) — BRIMNES Bücherregal - schwarz 60x190 cm | colour_black | — |
| [ikea_40395245](candidates/ikea_40395245.json) — NEIDEN Bettgestell - Kiefer 90x200 cm | colour_beige | — |
| [ikea_40503546](candidates/ikea_40503546.json) — SKRUVBY Bücherregal - weiß 60x140 cm | colour_white | — |
| [ikea_40594928](candidates/ikea_40594928.json) — BILLY Bücherregal - blau 40x28x202 cm | colour_blue | — |
| [ikea_40596159](candidates/ikea_40596159.json) — HEMNES Bücherregal - graugrün/hellbraun lasiert 90x197 cm | colour_grey_green, colour_light_brown, finish_lasiert | — |
| [ikea_49508200](candidates/ikea_49508200.json) — TOSSBERG / MALSKÄR Drehstuhl - Grann hellbraun/schwarz | colour_light_brown, colour_black | — |
| [ikea_49528118](candidates/ikea_49528118.json) — MITTZON Schreibtisch - Birkenfurnier/weiß 140x80 cm | colour_white, surface_birch_veneer | — |
| [ikea_50308686](candidates/ikea_50308686.json) — ALEFJÄLL Drehstuhl - Grann beige | colour_beige | — |
| [ikea_50508652](candidates/ikea_50508652.json) — BILLY Bücherregal - braun Nussbaumnachbildung 80x28x202 cm | colour_brown, appearance_walnut_effect | — |
| [ikea_50573591](candidates/ikea_50573591.json) — KRYLBO Drehstuhl - Tonerud blau | colour_blue | — |
| [ikea_50609750](candidates/ikea_50609750.json) — BRYTNING Schreibtisch - grün 110x53x75 cm | colour_green | — |
| [ikea_50626250](candidates/ikea_50626250.json) — ANKARUDDEN Kleiderschrank mit Schiebetüren - Eichenachbildung 98x60x190 cm | colour_brown, appearance_oak_effect | — |
| [ikea_59099136](candidates/ikea_59099136.json) — BRIMNES Bettgestell, Kopfteil und Schublade - weiß 140x200 cm | colour_white | — |
| [ikea_59417252](candidates/ikea_59417252.json) — LAGKAPTEN / ADILS Schreibtisch - Eicheneff wlas/schwarz 140x60 cm | colour_black, appearance_oak_effect | wlas unexpanded |
| [ikea_59481667](candidates/ikea_59481667.json) — KALLAX / LAGKAPTEN Schreibtischkombination - weiß/Eicheneff wlas 77x159x147 cm | appearance_oak_effect | Colour review; Colour withheld; wlas unexpanded |
| [ikea_60214159](candidates/ikea_60214159.json) — MALM Schreibtisch - weiß 140x65 cm | colour_white | — |
| [ikea_60407271](candidates/ikea_60407271.json) — HAUGA Kleiderschrank mit Schiebetüren - grau 118x55x199 cm | colour_grey | — |
| [ikea_60413502](candidates/ikea_60413502.json) — HEMNES Bücherregal - weiß gebeizt/hellbraun 90x197 cm | colour_light_brown, colour_white, finish_stained | Colour review |
| [ikea_60446786](candidates/ikea_60446786.json) — LISABO Stuhl - schwarz | colour_black | — |
| [ikea_60484764](candidates/ikea_60484764.json) — MICKE Schreibtisch - Eicheneff wlas 73x50 cm | appearance_oak_effect | Colour unknown; wlas unexpanded |
| [ikea_60493546](candidates/ikea_60493546.json) — RENBERGET Drehstuhl - Bomstad schwarz | colour_black | — |
| [ikea_60538955](candidates/ikea_60538955.json) — HATTEFJÄLL Drehstuhl mit Armlehnen - Gunnared beige/weiß | colour_white, colour_beige | — |
| [ikea_69416884](candidates/ikea_69416884.json) — LAGKAPTEN / ADILS Schreibtisch - Eicheneff wlas/schwarz 120x60 cm | colour_black, appearance_oak_effect | wlas unexpanded |
| [ikea_70214192](candidates/ikea_70214192.json) — MALM Schreibtisch mit Ausziehplatte - weiß 151x65 cm | colour_white | — |
| [ikea_70261131](candidates/ikea_70261131.json) — GERSBY Bücherregal - weiß 60x180 cm | colour_white | — |
| [ikea_70261150](candidates/ikea_70261150.json) — MARKUS Drehstuhl - Vissle dunkelgrau Mittelgroß | colour_dark_grey | — |
| [ikea_70367458](candidates/ikea_70367458.json) — ALEFJÄLL Drehstuhl - Glose schwarz | colour_black | — |
| [ikea_70453762](candidates/ikea_70453762.json) — RAKKESTAD Kleiderschrank mit 3 Türen - schwarzbraun 117x176 cm | colour_black_brown | Colour review |
| [ikea_70489389](candidates/ikea_70489389.json) — MILLBERGET Drehstuhl - Murum beige | colour_beige | — |
| [ikea_70492202](candidates/ikea_70492202.json) — FLINTAN Drehstuhl - beige | colour_beige | — |
| [ikea_70593606](candidates/ikea_70593606.json) — RÅDMANSÖ Kleiderschrank - braun Nussbaumnachbildung 118x64x190 cm | colour_brown, appearance_walnut_effect | — |
| [ikea_70609914](candidates/ikea_70609914.json) — KILBERGET Kommode mit 3 Schubladen - weiß 86x78 cm | colour_white | — |
| [ikea_70610738](candidates/ikea_70610738.json) — HEMNES Kommode mit 3 Schubladen - graugrün/hellbraun lasiert 108x96 cm | colour_grey_green, colour_light_brown, finish_lasiert | Colour review |
| [ikea_79211702](candidates/ikea_79211702.json) — NORDLI Kommode mit 8 Schubladen - anthrazit 160x99 cm | colour_anthracite | Colour review |
| [ikea_80400476](candidates/ikea_80400476.json) — BRIMNES Kleiderschrank 2-türig - schwarz 78x50x190 cm | colour_black | — |
| [ikea_80458976](candidates/ikea_80458976.json) — IDANÄS Bettgestell gepolstert mit Aufbew. - Gunnared dunkelgrau 180x200 cm | colour_dark_grey, construction_upholstered | Colour review |
| [ikea_80484763](candidates/ikea_80484763.json) — MICKE Schreibtisch - Eicheneff wlas 105x50 cm | appearance_oak_effect | Colour unknown; wlas unexpanded |
| [ikea_80507627](candidates/ikea_80507627.json) — UTESPELARE Gamingschreibtisch - schwarz 160x80 cm | colour_black | — |
| [ikea_80508641](candidates/ikea_80508641.json) — BILLY Bücherregal - braun Nussbaumnachbildung 40x28x202 cm | colour_brown, appearance_walnut_effect | — |
| [ikea_80510639](candidates/ikea_80510639.json) — JÄRVFJÄLLET Drehstuhl mit Armlehnen - Glose schwarz | colour_black | — |
| [ikea_80575881](candidates/ikea_80575881.json) — BRUKSVARA Kleiderschrank mit Schiebetüren - weiß 80x191 cm | colour_white | — |
| [ikea_80608122](candidates/ikea_80608122.json) — GULLABERG Bettgestell + Mittelbalken - weiß 180x200 cm | colour_white | — |
| [ikea_80609744](candidates/ikea_80609744.json) — BRYTNING Schreibtisch - weiß 110x53x75 cm | colour_white | — |
| [ikea_80609904](candidates/ikea_80609904.json) — GULLABERG Kleiderschrank - weiß 128x64x201 cm | colour_white | — |
| [ikea_80613393](candidates/ikea_80613393.json) — UTKLASSNING Gamingstuhl - Gräsnäs anthrazit/schwarz | colour_anthracite, colour_black | — |
| [ikea_80627149](candidates/ikea_80627149.json) — ANKARUDDEN Kommode mit 4 Schubladen - Eichenachbildung 80x48x107 cm | colour_brown, appearance_oak_effect | — |
| [ikea_80630477](candidates/ikea_80630477.json) — LILLBERGET Kommode mit 3 Schubladen - weiß 70x43x68 cm | colour_white | — |
| [ikea_89177566](candidates/ikea_89177566.json) — LÅNGFJÄLL Konferenzstuhl - Gunnared beige/schwarz | colour_black, colour_beige | — |
| [ikea_89227731](candidates/ikea_89227731.json) — SLÄKT Bettgestell, Unterbett+Aufbewahrung - weiß 90x200 cm | colour_white | — |
| [ikea_90301225](candidates/ikea_90301225.json) — BRIMNES Bücherregal - weiß 60x190 cm | colour_white | — |
| [ikea_90349326](candidates/ikea_90349326.json) — HEMNES Tagesbettgestell/3 Schubladen - weiß 80x200 cm | colour_white | — |
| [ikea_90371765](candidates/ikea_90371765.json) — HEMNES Bücherregal - weiß gebeizt 90x197 cm | colour_white, finish_stained | — |
| [ikea_90493446](candidates/ikea_90493446.json) — VISTHUS Kleiderschrank - grau/weiß 122x59x216 cm | colour_white, colour_grey | — |
| [ikea_90493955](candidates/ikea_90493955.json) — TORALD Schreibtisch - weiß 65x40 cm | colour_white | — |
| [ikea_90507603](candidates/ikea_90507603.json) — HUVUDSPELARE Gamingstuhl - schwarz | colour_black | — |
| [ikea_90571528](candidates/ikea_90571528.json) — MATCHSPEL Gamingstuhl - Bomstad hellgrau | colour_light_grey | — |
| [ikea_90602803](candidates/ikea_90602803.json) — BRIMNES Kleiderschrank 2-türig - grau 78x50x190 cm | colour_grey | — |
| [jysk_3601094](candidates/jysk_3601094.json) — Schreibtisch TRAPPEDAL 48x95 Eiche/schwarz | colour_black, appearance_oak_named_decor_foil | — |
| [jysk_3601264](candidates/jysk_3601264.json) — Schreibtisch TRAPPEDAL 48x95 1 Schublade Eiche/weiß | colour_white, appearance_oak_named_decor_foil | — |
| [jysk_3630134](candidates/jysk_3630134.json) — Schreibtisch KNABSTRUP 40x100 1 Schublade Eiche | appearance_oak_named_decor_foil | Colour unknown |
| [jysk_3630135](candidates/jysk_3630135.json) — Schreibtisch KNABSTRUP 40x100 1 Schublade weiß | colour_white | — |
| [jysk_3650044](candidates/jysk_3650044.json) — Schreibtisch ASTRUP 60x120 schwarz | colour_black | — |
| [jysk_3650045](candidates/jysk_3650045.json) — Schreibtisch ASTRUP 40x60 schwarz | colour_black | — |
| [jysk_3670089](candidates/jysk_3670089.json) — Schreibtisch STAUNING 60x120 schwarz | colour_black | — |


## Validation and remaining decision

JSON structure, 106 exact IDs, page/receipt/candidate hashes, retained field hashes, evidence
references, vocabulary membership, duplicates and ID syntax were checked offline. Candidates
retain empty production style tags and no approvals. Application code is unchanged; application
tests are not evidence needed for these new review artifacts. The one-off research normalizer
is /tmp/roomcraft-style-review-source.py; its hash and the shared parser hash are retained in
the JSON. Each tag also records its source and normalization for review without adopting that
script as a production importer.

Before promotion, review the vocabulary, five missing/withheld colour mappings and twelve
source differences, and decide how source attributes relate to the current style eligibility
field. Subjective style methods need separate evidence/evaluation; none replaces independent
CLIP comparisons or human K4 ratings.

**GenAI acknowledgement:** Codex, operated for Nam Tran (exact model ID unknown), drafted the
policy and mechanically normalized cached source fields. All labels are review candidates.
No participants, approvals, image assessments or paid model results were invented.
