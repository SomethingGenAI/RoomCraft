# Source-checked 80-product engineering catalogue

**30 November 2026:** 80 complete planning selections across 18 categories. All 80 pass
explicit in-store shopping/self-transport planning; 78 pass home-delivery availability
at 80331. EKENASET 60506898/40517906 remain unavailable for home delivery there.
Self-transport store stock is **unconfirmed**. Source extraction, recorded review assertions
and validation were automated and dated; these are not completed human source/use review.
Physical measurements, human review/acceptance and final checkout remain pending.

[Catalogue JSON](expanded-beta-catalogue.json) · [review evidence](expanded-beta-review-2026-11-30.json) ·
[portable real image vectors](expanded-image-vectors-2026-11-30.json) · [solver support](../../docs/furniture-support.md).
Earlier 20-selection files and exact-basket quotes remain unchanged historical evidence.

## Current application state — 4 December 2026

The imported database catalogue contains **80 products and 21 variant groups** and is connected
through Picks to Furnish, including planning and manual-check endpoints. The current delivery
observation finds **78 eligible at 80331**; the dated 30 November counts above remain historical.
Source extraction and recorded assertions are automated. Completed human source/use and physical
review remain **0**, and all **80 photo grants are unconfirmed**, so display URLs are withheld.

Furnish displays sourced selected-item use/operating clearances from a matching plan snapshot
or explicitly labelled catalogue-policy fallback. A bounded real Gemini/Neon generation in
an authored 500 × 400 cm room passed exact fit/access/budget verification. A later pinned
cheaper edit preserved the pin but failed cheaper intent, leaving a B follow-up. These are
bounded software smoke results, not physical/UAT or KPI success. The active UI uses delivery
at 80331 and catalogue-default bed access; optional Feng Shui is outside the active app.

All 80 image+text vectors and their [development comparison](product-profile-dev-2026-12-03/README.md)
are implemented but unpromoted. Provisional-label precision@5 is equal at 45.56%; category
recall is 86.57% → 88.43%. The live image-only bundle remains unchanged.

## Delivery and self-transport

The selected standard non-member room-delivery tariff uses ordinary full-price order value:
**€89 through €400, €99 through €1,000, €159 above €1,000**. Code expands required purchase
lines and charges one order fee. Complete package weights enforce the 3,000 kg service limit.
Listed island postcodes add €220 and have curbside-only service. A country tariff does not
establish postcode stock or actual service availability. Discounted/second-chance prices
and unknown packing charges cannot inherit this tariff. These are indicative rates for
the selected service, rather than a booking or cheapest-service guarantee.

Self-transport means buying in-store and carrying purchases yourself: retailer delivery
is €0. Travel/van costs and Click & Collect fees are outside this mode. The chosen mode
and store bind verification identity; changing either requires fresh checks.

The accepted local-demo freshness tolerance is 30 days for price, stock and delivery.
Original observation dates and earlier explicit price expiry remain binding; cached
output cannot renew them.
Run the [current-date expiry report](README.md#current-date-expiry) for an operational
assessment; the counts above describe 30 November, rather than ongoing availability.

## Product and use scope

Beds include required parts/mattresses; lamps include full required bulb packs.
ÖKENSAND needs three bulbs, so its recipe buys and charges two two-packs.
Lamp heights are conservative fixture-maximum-plus-bulb bounds, rounded outward to cm,
rather than measured finished heights. LAUTERS/NYFORS use one locked setting within
published maxima. Socket reach, cable routes, light output and electrical installation
are outside the checked claim. Spare bulbs are purchases, not extra placed furniture.

BRYTNING carts use all supplied casters, brakes engaged, handle and retained shelf fitted.
Rolling routes and projecting contents are outside this stationary configuration.
Fixed tables require a reachable 60 cm approach on one chosen edge. Other reviewed
stationary fronts use a provisional 60 cm human-use allowance. Code independently requires
a continuous 60 cm route and 200 cm standing envelope. Beds use the declared one-sided
single-person or default both-sided configuration, with 80 cm on required sides.

ALEX drawers remain excluded: retention alone does not establish maximum travel.
The compound-clearance method accepts a reviewed mechanical bound plus a separate human
allowance; its synthetic 118 cm test example does not prove an ALEX stroke. Unresolved
wardrobe/shelf wall gaps, transforming pieces and elevated/shared-footprint categories
remain in the [future category handoff](../../docs/furniture-support.md#missing-rules-future-a-handoff).

## Sources and software evidence

Acquisition uses exact public IKEA Germany product pages, the repository extractor,
official variant-bound manuals/photos/package data, and the public endpoints used by
IKEA's website for postcode stock and ordinary regular prices. There is no official
IKEA partner integration. Missing facts stay withheld; packaging or image scaling cannot
supply assembled dimensions. Real Gemini and pinned independent CLIP vectors are exported
for all 80 images with exact source/model hashes. No user query or room is in that file.

All 80 self-transport and 78 delivery-eligible products produced independently checked
plans in an authored 800 × 700 cm room with an explicit €2,000 test budget. Delivered
totals and session readback passed. This is software integration evidence, not physical fit or UAT.

## Handoff

The 2 December review still finds no eligible wardrobe, bookcase/shelf or chest with real
door/drawer motion evidence. ROO-104/105 track those substantive coverage gaps; ROO-106
(Thanh) tracks the second retailer. An owned wardrobe may satisfy a requirement through
confirmed metadata, but a clothes rail does not silently substitute for a wardrobe.
The proposed 100-selection mix is recorded in decisions.md; existing facts are unchanged.

An assessment at **2 December 2026, 00:00 UTC** gives 78 delivery-eligible products at
80331, zero at 80333, and 80 self-transport-eligible products at 80333. This reuses existing
dated evidence; it is not new stock observation. Refresh operation and broader destination
evidence remain ROO-35. Choosing self-transport must be explicit.

### Deliberate set for later cheaper-alternative evaluation

These 20 source selections each have at least three cheaper, currently eligible same-category
merchandise choices under that dated self-transport assessment. Complete bed/bulb prices
come from compiled snapshots, not bare-frame prices. This selects future test inputs;
it does not establish fit for a real room, three successful substitutions or human style
similarity. Variant alternatives are not independent product families. Reassess after refresh.

| Category | IKEA article IDs (catalogue prefix ikea_) |
| --- | --- |
| Desk | 00582442, 10571532, 80507627 |
| Chair | 00457235, 00590480, 00635167 |
| Complete bed | 19564339, 80608122 |
| Side table | 20569977, 80619880, 40619882 |
| Coffee table | 30500355, 00541418, 70239710 |
| Armchair | 20523611, 50521682 |
| Complete floor lamp | 00321317, 10559257, 30405042, 90303106 |

“Find similar for less” ranks within the same category, then compares the complete delivered
basket before spending a placement attempt. More-expensive or unquotable replacements do
not consume the product limit; one shared time and solver-candidate budget still bounds
the search. An isolated failed candidate leaves earlier independently verified options
available with a limited result. Trusted-input mismatches, incomplete checking and geometry
disagreement block the result. Accepting an option still requires current-state verification.

| Owner | Next work |
| --- | --- |
| A with agents | Maintain and review sources, refresh observations, extend catalogue/geometry with meaningful boundary tests, and consume portable vectors. Keep unsupported facts excluded. |
| A with humans | Review assumptions/configurations; obtain drawer/mounting specifications or validated physical measurements; collect measured rooms, physical checks, real-user studies and final evaluation authorization. |
| B with A boundary review | Maintain the connected database/Picks/Furnish, intake and planning/manual-check flow; correct cheaper-edit intent while preserving pins and mandatory verification. The active UI uses 80331 delivery/catalogue-default bed access; additional mode/store and role/relationship controls remain separate choices. Nam/Luis (A), Ishani (B); human review pending. |

## Exact selections

Prices are complete merchandise totals before delivery, including required packs/components.
Dimensions are the compiler's conservative complete envelope, rather than retailer size labels.

| Category | Selection | Complete € | Envelope cm |
| --- | --- | ---: | --- |
| armchair | [EKENÄSET Sessel - Eiche/Gunnared beige](https://www.ikea.com/de/de/p/ekenaeset-sessel-eiche-gunnared-beige-60506898/) | 229.00 | 64×78×76 |
| armchair | [EKENÄSET Sessel - Eiche/Gunnared dunkelgrau](https://www.ikea.com/de/de/p/ekenaeset-sessel-eiche-gunnared-dunkelgrau-40517906/) | 229.00 | 64×78×76 |
| armchair | [OSKARSHAMN Ohrensessel - Tibbleby beige/grau](https://www.ikea.com/de/de/p/oskarshamn-ohrensessel-tibbleby-beige-grau-20523611/) | 299.00 | 82×86×99 |
| armchair | [OSKARSHAMN Ohrensessel - Tonerud rot](https://www.ikea.com/de/de/p/oskarshamn-ohrensessel-tonerud-rot-50521682/) | 299.00 | 82×86×99 |
| armchair | [STRANDMON Ohrensessel - Nordvalla dunkelgrau](https://www.ikea.com/de/de/p/strandmon-ohrensessel-nordvalla-dunkelgrau-20343224/) | 179.00 | 82×96×101 |
| armchair | [STRANDMON Ohrensessel - Tibbleby gelb](https://www.ikea.com/de/de/p/strandmon-ohrensessel-tibbleby-gelb-00613165/) | 229.00 | 82×96×101 |
| bed | [FÅGELFJÄLLET Bettgestell + Mittelbalken - elfenbeinweiß 140x200 cm](https://www.ikea.com/de/de/p/fagelfjaellet-bettgestell-mittelbalken-elfenbeinweiss-20607154/) | 259.00 | 152×207×115 |
| bed | [GULLABERG Bettgestell + Mittelbalken - weiß 180x200 cm](https://www.ikea.com/de/de/p/gullaberg-bettgestell-mittelbalken-weiss-80608122/) | 648.00 | 191×208×133 |
| bed | [NEIDEN Bettgestell - Kiefer 90x200 cm](https://www.ikea.com/de/de/p/neiden-bettgestell-kiefer-40395245/) | 135.00 | 94×205×79 |
| bed | [RAMNEFJÄLL Bettgestell, gepolstert - Idekulla beige/Luröy 160x200 cm](https://www.ikea.com/de/de/p/ramnefjaell-bettgestell-gepolstert-idekulla-beige-luroey-s19627247/) | 309.00 | 174×210×114 |
| bed | [SLATTUM Bettgestell, gepolstert - Vissle dunkelgrau 140x200 cm](https://www.ikea.com/de/de/p/slattum-bettgestell-gepolstert-vissle-dunkelgrau-00571245/) | 159.00 | 144×206×95 |
| bed | [TÄRNKULLEN Bettgestell, gepolstert - Tibbleby beige/grau/Luröy 140x200 cm](https://www.ikea.com/de/de/p/taernkullen-bettgestell-gepolstert-tibbleby-beige-grau-luroey-s19564339/) | 309.00 | 159×210×126 |
| bench | [MUSKAN Bank - weiß 58x38 cm](https://www.ikea.com/de/de/p/muskan-bank-weiss-50345957/) | 39.99 | 58×38×50 |
| bench | [RÅGRUND Bank - Bambus 78x37 cm](https://www.ikea.com/de/de/p/ragrund-bank-bambus-60549416/) | 49.99 | 78×37×47 |
| bench | [STOREDAMM Bank - Akazie 63x31 cm](https://www.ikea.com/de/de/p/storedamm-bank-akazie-20576162/) | 49.99 | 63×31×41 |
| chair | [HAUGA Stuhl - grau](https://www.ikea.com/de/de/p/hauga-stuhl-grau-30576717/) | 29.99 | 40×49×87 |
| chair | [HAUGA Stuhl - weiß](https://www.ikea.com/de/de/p/hauga-stuhl-weiss-10576718/) | 29.99 | 40×49×87 |
| chair | [LISABO Stuhl - Esche](https://www.ikea.com/de/de/p/lisabo-stuhl-esche-00457235/) | 39.99 | 46×51×80 |
| chair | [LISABO Stuhl - schwarz](https://www.ikea.com/de/de/p/lisabo-stuhl-schwarz-60446786/) | 39.99 | 46×51×80 |
| chair | [PINNTORP Stuhl - hellbraun lasiert/Kiefer](https://www.ikea.com/de/de/p/pinntorp-stuhl-hellbraun-lasiert-kiefer-00590480/) | 49.99 | 42×49×90 |
| chair | [PINNTORP Stuhl - schwarz lasiert/Kiefer](https://www.ikea.com/de/de/p/pinntorp-stuhl-schwarz-lasiert-kiefer-00635167/) | 34.99 | 42×49×90 |
| chair | [SANDSBERG Stuhl - schwarz](https://www.ikea.com/de/de/p/sandsberg-stuhl-schwarz-30605423/) | 12.00 | 39×47×77 |
| chair | [SANDSBERG Stuhl - weiß](https://www.ikea.com/de/de/p/sandsberg-stuhl-weiss-10605424/) | 12.00 | 39×47×77 |
| clothes rail | [MULIG Garderobenständer - weiß 99x152 cm](https://www.ikea.com/de/de/p/mulig-garderobenstaender-weiss-60179434/) | 9.99 | 99×46×152 |
| clothes rail | [TURBO Kleiderständer, innen/außen - schwarz 117x59 cm](https://www.ikea.com/de/de/p/turbo-kleiderstaender-innen-aussen-schwarz-40177233/) | 49.99 | 117×59×148 |
| coat rack | [EKRAR Garderobenständer - weiß 169 cm](https://www.ikea.com/de/de/p/ekrar-garderobenstaender-weiss-10415594/) | 19.99 | 63×63×169 |
| coffee table | [BORGEBY Couchtisch - schwarz 70 cm](https://www.ikea.com/de/de/p/borgeby-couchtisch-schwarz-30500355/) | 129.00 | 70×70×42 |
| coffee table | [HOLMERUD Couchtisch - Eichenachbildung 90x55 cm](https://www.ikea.com/de/de/p/holmerud-couchtisch-eichenachbildung-90540706/) | 59.99 | 55×90×40 |
| coffee table | [HOLMERUD Couchtisch - dunkelbraun 90x55 cm](https://www.ikea.com/de/de/p/holmerud-couchtisch-dunkelbraun-00541418/) | 59.99 | 55×90×40 |
| coffee table | [LACK Couchtisch - Eicheneff wlas 118x78 cm](https://www.ikea.com/de/de/p/lack-couchtisch-eicheneff-wlas-40431535/) | 39.99 | 78×118×45 |
| coffee table | [LACK Couchtisch - Eicheneff wlas 90x55 cm](https://www.ikea.com/de/de/p/lack-couchtisch-eicheneff-wlas-50319029/) | 19.99 | 90×55×45 |
| coffee table | [LACK Couchtisch - schwarzbraun 118x78 cm](https://www.ikea.com/de/de/p/lack-couchtisch-schwarzbraun-00104291/) | 39.99 | 78×118×45 |
| coffee table | [LACK Couchtisch - schwarzbraun 90x55 cm](https://www.ikea.com/de/de/p/lack-couchtisch-schwarzbraun-40104294/) | 19.99 | 90×55×45 |
| coffee table | [LACK Couchtisch - weiß 118x78 cm](https://www.ikea.com/de/de/p/lack-couchtisch-weiss-80449901/) | 39.99 | 78×118×45 |
| coffee table | [LACK Couchtisch - weiß 90x55 cm](https://www.ikea.com/de/de/p/lack-couchtisch-weiss-90449905/) | 19.99 | 90×55×45 |
| coffee table | [STOCKHOLM Couchtisch - Nussbaumfurnier 180x59 cm](https://www.ikea.com/de/de/p/stockholm-couchtisch-nussbaumfurnier-70239710/) | 299.00 | 59×180×40 |
| desk | [KALLAX Schreibtisch - schwarzbraun 111x39 cm](https://www.ikea.com/de/de/p/kallax-schreibtisch-schwarzbraun-00582442/) | 49.99 | 111×39×77 |
| desk | [LAGKAPTEN / ADILS Schreibtisch - Eicheneff wlas/schwarz 120x60 cm](https://www.ikea.com/de/de/p/lagkapten-adils-schreibtisch-eicheneff-wlas-schwarz-s69416884/) | 39.99 | 120×60×73 |
| desk | [LAGKAPTEN / ADILS Schreibtisch - Eicheneff wlas/schwarz 140x60 cm](https://www.ikea.com/de/de/p/lagkapten-adils-schreibtisch-eicheneff-wlas-schwarz-s59417252/) | 44.99 | 140×60×73 |
| desk | [TORALD Schreibtisch - weiß 65x40 cm](https://www.ikea.com/de/de/p/torald-schreibtisch-weiss-90493955/) | 20.00 | 65×40×75 |
| desk | [UTESPELARE Gamingschreibtisch - Eschenachbildung/grau 160x80 cm](https://www.ikea.com/de/de/p/utespelare-gamingschreibtisch-eschenachbildung-grau-10571532/) | 199.00 | 160×80×78 |
| desk | [UTESPELARE Gamingschreibtisch - schwarz 160x80 cm](https://www.ikea.com/de/de/p/utespelare-gamingschreibtisch-schwarz-80507627/) | 199.00 | 160×80×78 |
| floor lamp | [BARLAST Standleuchte - schwarz/weiß 150 cm](https://www.ikea.com/de/de/p/barlast-standleuchte-schwarz-weiss-10430368/) | 9.79 | 34×34×161 |
| floor lamp | [HEKTOGRAM Deckenfluter - silberfarben/weiß](https://www.ikea.com/de/de/p/hektogram-deckenfluter-silberfarben-weiss-40477726/) | 24.98 | 24×24×187 |
| floor lamp | [KINNAHULT Standleuchte - Esche/weiß 150 cm](https://www.ikea.com/de/de/p/kinnahult-standleuchte-esche-weiss-10559257/) | 64.98 | 37×37×162 |
| floor lamp | [LAUTERS Standleuchte - Esche/weiß](https://www.ikea.com/de/de/p/lauters-standleuchte-esche-weiss-30405042/) | 64.98 | 62×62×163 |
| floor lamp | [LAUTERS Standleuchte - braun Esche/weiß](https://www.ikea.com/de/de/p/lauters-standleuchte-braun-esche-weiss-80405073/) | 64.98 | 62×62×163 |
| floor lamp | [NYFORS Standleuchte - vernickelt weiß](https://www.ikea.com/de/de/p/nyfors-standleuchte-vernickelt-weiss-90303106/) | 84.98 | 56×56×180 |
| floor lamp | [TÅGARP Deckenfluter - schwarz/weiß](https://www.ikea.com/de/de/p/tagarp-deckenfluter-schwarz-weiss-20404095/) | 14.98 | 24×24×191 |
| floor lamp | [ÅRSTID Standleuchte - Messing/weiß](https://www.ikea.com/de/de/p/arstid-standleuchte-messing-weiss-00321317/) | 44.98 | 36×36×167 |
| floor lamp | [ÅRSTID Standleuchte - vernickelt/weiß](https://www.ikea.com/de/de/p/arstid-standleuchte-vernickelt-weiss-60163862/) | 44.98 | 36×36×167 |
| floor lamp | [ÖKENSAND Standleuchte - Buche/weiß](https://www.ikea.com/de/de/p/oekensand-standleuchte-buche-weiss-00541526/) | 45.97 | 48×48×164 |
| footstool | [EKENÄSET Hocker - Eichenachbildung/Axvall elfenbeinweiß](https://www.ikea.com/de/de/p/ekenaeset-hocker-eichenachbildung-axvall-elfenbeinweiss-10624413/) | 80.00 | 59×43×40 |
| footstool | [EKENÄSET Hocker - Nussbaumnachbildung/Kilanda hellbeige](https://www.ikea.com/de/de/p/ekenaeset-hocker-nussbaumnachbildung-kilanda-hellbeige-90624428/) | 80.00 | 59×43×40 |
| footstool | [GLOSTAD Hocker - Knisa dunkelgrau](https://www.ikea.com/de/de/p/glostad-hocker-knisa-dunkelgrau-20573286/) | 50.00 | 58×68×41 |
| open storage table | [HOLMERUD Beistelltisch - Eichenachbildung 80x31 cm](https://www.ikea.com/de/de/p/holmerud-beistelltisch-eichenachbildung-40541421/) | 49.99 | 80×31×52 |
| open storage table | [HOLMERUD Beistelltisch - dunkelbraun 80x31 cm](https://www.ikea.com/de/de/p/holmerud-beistelltisch-dunkelbraun-20538721/) | 49.99 | 80×31×52 |
| pouf | [EMMISLÖV Pouf - Skiftebo gelb](https://www.ikea.com/de/de/p/emmisloev-pouf-skiftebo-gelb-90570246/) | 39.99 | 42×42×43 |
| pouf | [EMMISLÖV Pouf - Vissle dunkelgrau](https://www.ikea.com/de/de/p/emmisloev-pouf-vissle-dunkelgrau-90525961/) | 39.99 | 42×42×43 |
| shoe rack | [TJUSIG Schuhaufbewahrung - schwarz 79x32x37 cm](https://www.ikea.com/de/de/p/tjusig-schuhaufbewahrung-schwarz-10152639/) | 49.99 | 79×32×37 |
| shoe rack | [TJUSIG Schuhaufbewahrung - weiß 79x32x37 cm](https://www.ikea.com/de/de/p/tjusig-schuhaufbewahrung-weiss-30152638/) | 49.99 | 79×32×37 |
| shoe rack | [ÄLGANÄS Schuhaufbewahrung - schwarz 76x24x59 cm](https://www.ikea.com/de/de/p/aelganaes-schuhaufbewahrung-schwarz-20585883/) | 19.99 | 76×24×59 |
| shoe storage bench | [RAGGBERG Bank mit Schuhablage - Kiefer 60x35x45 cm](https://www.ikea.com/de/de/p/raggberg-bank-mit-schuhablage-kiefer-20611127/) | 25.00 | 60×35×45 |
| shoe storage bench | [TJUSIG Bank mit Schuhablage - schwarz 108x34x50 cm](https://www.ikea.com/de/de/p/tjusig-bank-mit-schuhablage-schwarz-50152703/) | 79.99 | 108×34×50 |
| shoe storage bench | [TJUSIG Bank mit Schuhablage - weiß 108x34x50 cm](https://www.ikea.com/de/de/p/tjusig-bank-mit-schuhablage-weiss-70152702/) | 79.99 | 108×34×50 |
| side table | [BORGEBY Beistelltisch - Birkenfurnier 46 cm](https://www.ikea.com/de/de/p/borgeby-beistelltisch-birkenfurnier-80619880/) | 79.99 | 46×46×55 |
| side table | [BORGEBY Beistelltisch - schwarz 46 cm](https://www.ikea.com/de/de/p/borgeby-beistelltisch-schwarz-40619882/) | 79.99 | 46×46×55 |
| side table | [KNARREVIK Ablagetisch - schwarz 42x34x52 cm](https://www.ikea.com/de/de/p/knarrevik-ablagetisch-schwarz-20569977/) | 14.00 | 42×34×52 |
| side table | [LACK Beistelltisch - Eicheneff wlas 55x55 cm](https://www.ikea.com/de/de/p/lack-beistelltisch-eicheneff-wlas-70319028/) | 9.99 | 55×55×45 |
| side table | [LACK Beistelltisch - schwarzbraun 55x55 cm](https://www.ikea.com/de/de/p/lack-beistelltisch-schwarzbraun-80104268/) | 9.99 | 55×55×45 |
| side table | [LACK Beistelltisch - weiß 35x35 cm](https://www.ikea.com/de/de/p/lack-beistelltisch-weiss-30514791/) | 6.99 | 35×35×35 |
| side table | [LACK Beistelltisch - weiß 55x55 cm](https://www.ikea.com/de/de/p/lack-beistelltisch-weiss-30449908/) | 9.99 | 55×55×45 |
| sofa | [KLIPPAN 2er-Sofa - Grimsmåla schwarz/beige](https://www.ikea.com/de/de/p/klippan-2er-sofa-grimsmala-schwarz-beige-s89625202/) | 249.00 | 180×88×66 |
| sofa | [KLIPPAN 2er-Sofa - Vissle grau](https://www.ikea.com/de/de/p/klippan-2er-sofa-vissle-grau-s79010614/) | 229.00 | 180×88×66 |
| sofa | [KLIPPAN 2er-Sofa - Vissle grün](https://www.ikea.com/de/de/p/klippan-2er-sofa-vissle-gruen-s79561663/) | 229.00 | 180×88×66 |
| stool | [KYRRE Hocker - Birke](https://www.ikea.com/de/de/p/kyrre-hocker-birke-60416925/) | 19.99 | 42×48×45 |
| stool | [KYRRE Hocker - elfenbeinweiß](https://www.ikea.com/de/de/p/kyrre-hocker-elfenbeinweiss-10608130/) | 19.99 | 42×48×45 |
| stool | [PERJOHAN Hocker mit Aufbewahrung - Kiefer](https://www.ikea.com/de/de/p/perjohan-hocker-mit-aufbewahrung-kiefer-80485338/) | 29.99 | 49×28×45 |
| storage trolley | [BRYTNING Aufbewahrung - grün 29x40x47 cm](https://www.ikea.com/de/de/p/brytning-aufbewahrung-gruen-10609752/) | 39.99 | 29×40×47 |
| storage trolley | [BRYTNING Aufbewahrung - weiß 29x40x47 cm](https://www.ikea.com/de/de/p/brytning-aufbewahrung-weiss-00598532/) | 39.99 | 29×40×47 |

### Deliberate set for later cheaper-alternative evaluation

These 20 source selections each have at least three cheaper, currently eligible same-category
merchandise choices under that dated self-transport assessment. Complete bed/bulb prices
come from compiled snapshots, not bare-frame prices. This selects future test inputs;
it does not establish fit for a real room, three successful substitutions or human style
similarity. Variant alternatives are not independent product families. Reassess after refresh.

| Category | IKEA article IDs (catalogue prefix ikea_) |
| --- | --- |
| Desk | 00582442, 10571532, 80507627 |
| Chair | 00457235, 00590480, 00635167 |
| Complete bed | 19564339, 80608122 |
| Side table | 20569977, 80619880, 40619882 |
| Coffee table | 30500355, 00541418, 70239710 |
| Armchair | 20523611, 50521682 |
| Complete floor lamp | 00321317, 10559257, 30405042, 90303106 |

“Find similar for less” ranks within the same category, then compares the complete delivered
basket before spending a placement attempt. More-expensive or unquotable replacements do
not consume the product limit; one shared time and solver-candidate budget still bounds
the search. An isolated failed candidate leaves earlier independently verified options
available with a limited result. Trusted-input mismatches, incomplete checking and geometry
disagreement block the result. Accepting an option still requires current-state verification.

| Owner | Next work |
| --- | --- |
| A with agents | Maintain and review sources, refresh observations, extend catalogue/geometry with meaningful boundary tests, and consume portable vectors. Keep unsupported facts excluded. |
| A with humans | Review assumptions/configurations; obtain drawer/mounting specifications or validated physical measurements; collect measured rooms, physical checks, real-user studies and final evaluation authorization. |
| B with A boundary review | Connect intake, taste/selection, production API/UI; collect mode/store and role/relationship choices; show restrictions and exact current verified results after every edit. Nam/Luis (A), Ishani (B); review pending. |
