"""Fifty original furniture construction studies; standard library only."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from xml.etree import ElementTree as ET

NAMES = [
    "Eschenrahmen",
    "Fensterbankstudio",
    "Gebogene Birke",
    "Werkstatt am Hof",
    "Leinen und Stahl",
    "Kleine Bibliothek",
    "Weiche Kante",
    "Ahornatelier",
    "Kassettenzimmer",
    "Kompakter Klassiker",
    "Eckbankbett",
    "Lesenische",
    "Bogenholz",
    "Schreibtischinsel",
    "Schmale Fuge",
    "Pfosten und Polster",
    "Rundes Arbeitszimmer",
    "Wiener Geflecht",
    "Kufen im Alltag",
    "Schubladenstudio",
    "Offenes Gestell",
    "Wohnliches Raster",
    "Tisch am Fenster",
    "Schalenstuhl",
    "Birkenbox",
    "Faltkante",
    "Breites Kopfteil",
    "Kleines Archiv",
    "Leichte Rohre",
    "Verdeckter Sockel",
    "Doppelte Ablage",
    "Taschenfeder",
    "Ruhiger Winkel",
    "Dunkle Zarge",
    "Neue Furnierlinie",
    "Bandstahl",
    "Sanfte Nische",
    "Buch und Bett",
    "Handwerklicher Rahmen",
    "Kleine Wohnecke",
    "Freie Rundung",
    "Schlanker Sekretaer",
    "Massiver Rand",
    "Latten und Leinwand",
    "Gerundete Module",
    "Schlichtes Tagesbett",
    "Seitliche Ablage",
    "Kork und Eiche",
    "Gefaltetes Metall",
    "Alltagsatelier",
]
PALETTES = [
    ("#c8ac83", "#a8875e", "#6e786b", "#e5e3d8", "#d8cbb8"),
    ("#dcc5a0", "#b59a72", "#647c8b", "#e7e9e4", "#d8d2c7"),
    ("#ad8262", "#79563e", "#b29b84", "#ede7dc", "#cbc5b7"),
    ("#d7cdb5", "#b4a68d", "#9c735f", "#e4ded2", "#d0cdc2"),
    ("#9c7d62", "#6e5745", "#7d8893", "#e4e6e5", "#c6beb1"),
    ("#d9b786", "#b58c5a", "#6b8580", "#eee9df", "#dbd2bd"),
    ("#c0ab8d", "#97836b", "#8d7e8d", "#e4e0dc", "#d1c8b9"),
    ("#b58c65", "#8b6545", "#798477", "#e6e1d6", "#d3c4ad"),
    ("#d9cfba", "#b6a78b", "#a59064", "#e8e7e0", "#d8d5ca"),
    ("#a78e77", "#7b6654", "#697986", "#e3e1db", "#c5bdb1"),
]
BED_IDEAS = [
    "Polsterbett mit breitem Rand",
    "Lattenkopfteil und schmaler Holzrahmen",
    "Tagesbett mit Seitenlehne",
    "Bett mit zwei Stauraumauszuegen",
    "Bodennahe Plattform mit Ablage",
    "Rohrrahmen mit Textilkopfteil",
    "Geteiltes gepolstertes Kopfteil",
    "Kassettenkopfteil auf Holzsockel",
    "Bett mit umlaufender weicher Schale",
    "Asymmetrisches Kopfteil mit Buchablage",
]
DESK_IDEAS = [
    "linsenfoermige Platte",
    "gerundeter Nierentisch",
    "Schreibtisch mit seitlicher Ruecklaufplatte",
    "schlanke Rechteckplatte mit Kabelkanal",
    "abgeschraegte Werkplatte",
    "Tisch mit abgerundeter Benutzerbucht",
    "Sekretaer mit erhoehter Ablage",
    "ovale Platte auf Doppelgestell",
    "Platte mit seitlichem Stauraumfluegel",
    "zweiteilige Arbeitsplatte",
]


def rect(x: float, y: float, w: float, h: float, fill: str, r: float = 0, extra: str = "") -> str:
    return (
        f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" rx="{r:g}" fill="{fill}" {extra}/>'
    )


def path(
    d: str, fill: str = "none", stroke: str = "none", width: float = 1, extra: str = ""
) -> str:
    return f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{width:g}" {extra}/>'


def ellipse(x: float, y: float, rx: float, ry: float, fill: str, extra: str = "") -> str:
    return f'<ellipse cx="{x:g}" cy="{y:g}" rx="{rx:g}" ry="{ry:g}" fill="{fill}" {extra}/>'


def group(body: str, x: float = 0, y: float = 0, scale: float = 1, extra: str = "") -> str:
    return f'<g transform="translate({x:g} {y:g}) scale({scale:g})" {extra}>{body}</g>'


def wood(x: float, y: float, w: float, h: float, r: float = 2) -> str:
    return (
        rect(x, y, w, h, "url(#wood)", r)
        + rect(x, y, w, h, "url(#grain)", r)
        + rect(x + 1, y + 1, w - 2, h - 2, "none", r, 'stroke="#fff" stroke-opacity=".25"')
    )


def defs(p: tuple[str, ...], seed: int) -> str:
    light, dark, cloth, linen, floor = p
    return f'''<defs>
<linearGradient id="wood" x1="0" y1="0" x2="1" y2=".5">
<stop stop-color="{light}"/>
<stop offset=".55" stop-color="{light}"/>
<stop offset="1" stop-color="{dark}"/>
</linearGradient>
<linearGradient id="cloth" x2=".3" y2="1">
<stop stop-color="{cloth}"/>
<stop offset=".5" stop-color="{cloth}"/>
<stop offset="1" stop-color="{dark}"/>
</linearGradient>
<radialGradient id="linen">
<stop stop-color="{linen}"/>
<stop offset=".72" stop-color="{linen}"/>
<stop offset="1" stop-color="#b9b6aa"/>
</radialGradient>
<linearGradient id="metal" x2="1" y2="0">
<stop stop-color="#454b49"/>
<stop offset=".4" stop-color="#929894"/>
<stop offset=".6" stop-color="#656b68"/>
<stop offset="1" stop-color="#343a37"/>
</linearGradient>
<filter id="shadow" x="-40%" y="-40%" width="180%" height="190%">
<feDropShadow dx="2" dy="4" stdDeviation="3" flood-color="#282620" flood-opacity=".26"/>
</filter>
<filter id="soft" x="-30%" y="-30%" width="160%" height="180%">
<feDropShadow dx="0" dy="1.5" stdDeviation="1.4" flood-color="#282620" flood-opacity=".28"/>
</filter>
<pattern id="grain" width="31" height="140" patternUnits="userSpaceOnUse">
<path d="M3 0Q8 38 3 70T5 140M14 0Q8 40 14 80T15 140M25 0Q31 35 25 80T27 140" fill="none"
stroke="{dark}" stroke-width=".6" opacity=".26"/>
<path d="M7 0Q11 55 9 140M22 0Q17 75 20 140" fill="none" stroke="#fff9e0" stroke-width=".6"
opacity=".22"/>
</pattern>
<pattern id="weave" width="4" height="4" patternUnits="userSpaceOnUse">
<path d="M0 1H4M1 0V4" stroke="#fff" stroke-width=".4" opacity=".18"/>
<path d="M0 3H4M3 0V4" stroke="#1c2524" stroke-width=".3" opacity=".12"/>
</pattern>
<pattern id="cane" width="6" height="6" patternUnits="userSpaceOnUse">
<rect width="6" height="6" fill="{light}"/>
<path d="M0 1H6M1 0V6M0 5H6M5 0V6" stroke="{dark}" stroke-width=".8"/>
<circle cx="3" cy="3" r=".8" fill="{dark}"/>
</pattern>
<pattern id="floor" width="150" height="50" patternUnits="userSpaceOnUse">
<rect width="150" height="50" fill="{floor}"/>
<path d="M0 0H150M0 25H150M0 50H150M45 0V25M110 25V50" stroke="{dark}" opacity=".18"
stroke-width=".7"/>
<path d="M0 7Q60 4 150 10M0 15Q85 19 150 14M0 34Q45 30 150 37M0 43Q55 47 150 41" fill="none"
stroke="{dark}" opacity=".1" stroke-width=".7"/>
</pattern>
</defs>'''


def pillow(x: float, y: float, w: float, h: float, angle: int = 0) -> str:
    d = (
        f"M{x + 3} {y + 3}Q{x + w / 2} {y - 2} {x + w - 3} {y + 3}"
        f"Q{x + w + 3} {y + h / 2} {x + w - 3} {y + h - 2}"
        f"Q{x + w / 2} {y + h + 3} {x + 3} {y + h - 2}"
        f"Q{x - 3} {y + h / 2} {x + 3} {y + 3}Z"
    )
    return (
        f'<g transform="rotate({angle} {x + w / 2} {y + h / 2})">'
        + path(d, "url(#linen)", extra='filter="url(#soft)"')
        + path(
            f"M{x + 6} {y + 6}Q{x + w / 2} {y + 2} {x + w - 6} {y + 6}",
            stroke="#fff",
            width=0.6,
            extra='opacity=".7"',
        )
        + "</g>"
    )


def bed(style: int, n: int, p: tuple[str, ...]) -> str:
    s = wood(0, 0, 140, 212, 4)
    if style == 0:
        s = rect(-4, -7, 148, 224, "url(#cloth)", 15) + rect(-4, -7, 148, 224, "url(#weave)", 15)
        s += rect(-5, -12, 150, 31, "url(#cloth)", 12)
        for x in range(10, 140, 24):
            s += path(f"M{x} -8V16", stroke=p[3], width=0.6, extra='opacity=".35"')
    elif style == 1:
        s += wood(-4, -9, 148, 24)
        for x in range(2, 140, 10):
            s += rect(x, -6, 5, 18, p[1], 1)
    elif style == 2:
        s += wood(-9, -6, 15, 221, 5) + wood(-9, -9, 155, 20, 4)
    elif style == 3:
        s += wood(-7, 65, 12, 64) + wood(-7, 137, 12, 64)
        s += path("M-5 83v23M-5 156v23", stroke=p[1], width=2)
        s += rect(1, -6, 138, 23, "url(#cloth)", 5)
    elif style == 4:
        s = wood(-10, -8, 160, 226, 2) + wood(140, -8, 23, 64, 2)
        s += rect(144, 11, 14, 21, p[2], 1)
    elif style == 5:
        s = rect(0, 0, 140, 212, p[1], 8)
        s += path("M-3 213V-6Q-3 -12 4 -12H136Q143 -12 143 -5V213", stroke="url(#metal)", width=5)
        s += rect(7, -7, 126, 28, "url(#cloth)", 6)
    elif style == 6:
        s += rect(-3, -13, 71, 34, "url(#cloth)", 8) + rect(72, -13, 71, 34, "url(#cloth)", 8)
    elif style == 7:
        s += wood(-5, -12, 150, 32, 2)
        for x in (4, 49, 94):
            s += rect(x, -7, 40, 20, "url(#cane)", 1, f'stroke="{p[1]}" stroke-width="2"')
    elif style == 8:
        s = rect(-7, -10, 154, 227, "url(#cloth)", 26) + rect(-7, -10, 154, 227, "url(#weave)", 26)
    else:
        s += wood(-5, -12, 172, 27, 3) + wood(143, 17, 24, 39, 2)
        for x in (147, 153, 159):
            s += rect(x, 21, 4, 25, p[2], 1)
    s += rect(5, 16, 130, 190, "url(#linen)", 12)
    if n % 3 == 0:
        s += pillow(15, 24, 110, 37, -2)
    else:
        s += pillow(11, 24, 56, 38, -3) + pillow(73, 24, 56, 38, 3)
    s += path("M6 76Q39 70 70 77Q100 71 134 76L134 197Q111 207 73 202Q36 208 6 199Z", "url(#cloth)")
    s += path("M6 76Q68 83 134 76L134 94Q70 100 6 92Z", p[2], extra='filter="url(#soft)"')
    s += path("M6 96H134V195Q71 205 6 197Z", "url(#weave)")
    for i, x in enumerate((13, 37, 91, 123)):
        s += path(
            f"M{x} 101Q{x + 7} 132 {x + 3} 156T{x + 5} 195",
            stroke=p[3],
            width=0.7,
            extra=f'opacity="{0.16 + i * 0.04}"',
        )
    if n % 5 == 0:
        for y in range(111, 192, 16):
            s += path(f"M10 {y}Q70 {y + 4} 130 {y}", stroke=p[3], width=1, extra='opacity=".38"')
    elif n % 5 == 1:
        s += path("M4 165Q65 172 136 162L136 190Q65 198 4 190Z", p[3])
        for x in range(8, 134, 5):
            s += path(f"M{x} 191v5", stroke=p[3], width=1)
    elif n % 5 == 2:
        for x in range(17, 133, 18):
            s += path(f"M{x} 98v97", stroke=p[3], width=1.5, extra='opacity=".3"')
    elif n % 5 == 3:
        s += path("M95 144L135 157L124 202L85 190Z", p[3], extra='filter="url(#soft)"')
        s += path(
            "M94 148L123 157M91 159L128 169M88 173L126 185",
            stroke=p[1],
            width=0.8,
            extra='opacity=".5"',
        )
    return s


def desk(style: int, n: int, p: tuple[str, ...]) -> str:
    shapes = [
        "M0 40Q0 3 80 0Q160 3 160 40Q160 77 80 80Q0 77 0 40Z",
        "M3 22Q13 -5 46 3Q77 16 103 5Q154 -8 160 31Q171 77 139 78Q103 65 75 76Q10 96 3 56Z",
        "M0 0H160V92H120V60H0Z",
        "M0 0H160V72H0Z",
        "M14 0H148L160 12V62L148 76H14L0 62V14Z",
        "M7 0H153Q160 0 160 7V76H111Q80 48 49 76H0V7Q0 0 7 0Z",
        "M0 0H160V78H0Z",
        "M38 0H122A38 38 0 0 1 122 76H38A38 38 0 0 1 38 0Z",
        "M0 0H160V84H109V66H0Z",
        "M0 0H103V71H0ZM109 0H160V83H109Z",
        "M0 0H160V76H0Z",
    ]
    s = ""
    support = n // 10
    if support == 0:
        s += path("M7 8L1 83M150 8l9 75", stroke="url(#metal)", width=5)
    elif support == 1:
        s += wood(5, 7, 32, 78, 3) + wood(125, 7, 29, 78, 3)
    elif support == 2:
        s += path("M6 82L25 11M135 11l20 71M6 80H35M125 80H155", stroke=p[1], width=6)
    elif support == 3:
        s += rect(8, 13, 12, 70, "url(#metal)", 4) + rect(140, 13, 12, 70, "url(#metal)", 4)
    else:
        s += wood(5, 8, 38, 77, 3) + path("M146 12V84H121", stroke="url(#metal)", width=4)
    s += path(shapes[style], "url(#wood)", p[1], 0.7, 'filter="url(#soft)"') + path(
        shapes[style], "url(#grain)"
    )
    if style in (3, 6):
        s += wood(3, 2, 154, 13, 1) + path("M12 9H148", stroke=p[1], width=0.8)
    if style == 8:
        s += rect(117, 46, 34, 30, "url(#cane)", 2) + path("M123 71h20", stroke=p[1], width=2)
    # Everyday objects remain subordinate to the tabletop silhouette.
    s += group(
        rect(0, 0, 49, 30, "#525c5f", 2)
        + rect(3, 3, 43, 23, "#253a42", 1)
        + path("M3 3H46L3 24Z", "#79949b", extra='opacity=".22"')
        + rect(0, 30, 49, 15, "#a4aaa8", 1)
        + rect(17, 40, 16, 4, "#777f7e", 1),
        53,
        20,
        0.87,
    )
    for x in range(56, 94, 5):
        for y in (48, 52):
            s += rect(x, y, 3, 2, "#596563", 0.3)
    # Keep the notebook in desk-local coordinates; a viewport-relative transform
    # origin displaces this scaled group differently in rooms and overview sheets.
    s += group(
        rect(0, 0, 20, 28, p[3], 1, 'filter="url(#soft)"')
        + path("M4 7H16M4 11H15M4 15H12", stroke=p[1], width=0.7),
        21,
        30,
        0.8,
    )
    s += ellipse(133, 26, 7, 7, p[3], 'filter="url(#soft)"') + ellipse(133, 26, 4.5, 4.5, "#635441")
    return s


def storage(style: int, w: int, h: int, doors: int, p: tuple[str, ...]) -> str:
    r = 9 if style in (3, 6, 9) else 2
    s = wood(0, 0, w, h, r)
    gap = 4
    for i in range(doors):
        x = gap + i * (w - gap) / doors
        dw = (w - gap) / doors - gap
        s += rect(x, 4, dw, h - 8, p[0] if style % 3 else p[3], max(r - 3, 1))
        if style in (0, 4):
            s += rect(x + 4, 9, dw - 8, h - 20, "url(#cane)", 1)
        elif style in (1, 5):
            for k in range(int(x + 4), int(x + dw - 3), 5 if style == 1 else 9):
                s += path(f"M{k} 7V{h - 10}", stroke=p[1], width=0.8, extra='opacity=".55"')
        elif style == 2:
            s += rect(x + 4, 9, dw - 8, h - 19, "none", 1, f'stroke="{p[1]}" stroke-width="1"')
        elif style == 6:
            s += path(
                f"M{x + 5} 8Q{x + dw / 2} 3 {x + dw - 5} 8V{h - 11}"
                f"Q{x + dw / 2} {h - 6} {x + 5} {h - 11}Z",
                "url(#wood)",
            )
        elif style == 7:
            s += rect(x + 3, 7, dw - 6, h - 15, "#98a7a5", 1, 'opacity=".48"')
            s += path(
                f"M{x + 5} {h - 13}L{x + dw - 5} 9", stroke="#f5f7f1", width=2, extra='opacity=".4"'
            )
        elif style == 8:
            s += path(f"M{x + 3} {h / 2}H{x + dw - 3}", stroke=p[1], width=1)
        if style in (3, 5, 8):
            s += ellipse(x + dw / 2, h - 10, 2, 1.8, p[1])
        else:
            s += rect(x + dw / 2 - 8, h - 10, 16, 2.5, "url(#metal)", 1)
    if style in (4, 9):
        s += rect(6, h - 2, w - 12, 5, p[1], 1)
    return s


def shelf(style: int, p: tuple[str, ...]) -> str:
    s = wood(0, 0, 46, 127, 2)
    rows = 3 + style % 3
    for row in range(rows):
        y = 4 + row * 119 / rows
        height = 119 / rows - 5
        s += rect(4, y, 38, height, p[1], 1)
        if (row + style) % 3 == 0:
            s += rect(7, y + 4, 31, height - 7, p[3], 2) + rect(17, y + 8, 11, 3, p[1], 1)
        else:
            for b in range(5):
                s += rect(
                    7 + b * 6,
                    y + 3 + b % 2,
                    4,
                    height - 6 - b % 2,
                    (p[3], p[2], p[0], "#856b53", "#adb0a1")[b],
                    0.4,
                )
        s += wood(2, y + height, 42, 3, 0.5)
    if style >= 5:
        s += path("M-2 0V127M48 0V127", stroke="url(#metal)", width=3)
    return s


def chair(style: int, p: tuple[str, ...], arm: bool = False) -> str:
    s = ""
    if style in (2, 5, 8):
        s += path("M7 7V59Q29 68 53 59V7", stroke="url(#metal)", width=4)
    elif style in (1, 4, 7):
        s += path("M8 13L4 63M49 13L54 63", stroke=p[1], width=5)
    else:
        s += path(
            "M29 40L9 65M29 40L48 65M29 40V7M29 40L0 34M29 40L58 34", stroke="url(#metal)", width=3
        )
    if style == 0:
        s += rect(5, 18, 49, 43, "url(#cloth)", 12) + rect(1, 0, 57, 22, "url(#cloth)", 10)
    elif style == 1:
        s += wood(7, 16, 45, 43, 9) + path("M4 16Q29 -3 55 16", stroke=p[1], width=8)
        s += rect(12, 22, 35, 29, "url(#cane)", 6)
    elif style == 2:
        s += path("M4 10Q29 -7 55 10L50 57Q29 68 8 57Z", p[0]) + rect(
            10, 25, 39, 29, "url(#cloth)", 9
        )
    elif style == 3:
        s += ellipse(29, 34, 28, 29, "url(#cloth)") + path(
            "M3 25Q29 -9 55 25", stroke=p[2], width=11
        )
    elif style == 4:
        s += wood(6, 20, 46, 40, 3) + wood(3, 1, 52, 14, 3)
        s += path("M10 15V24M48 15V24", stroke=p[1], width=3)
    elif style == 5:
        s += rect(7, 18, 45, 40, "url(#cane)", 6) + rect(1, 1, 57, 19, "url(#cane)", 4)
        s += path("M2 4H57M7 56H51", stroke="url(#metal)", width=3)
    elif style == 6:
        s += path("M0 20Q0 0 29 0T58 20V47Q58 64 29 63T0 47Z", "url(#cloth)")
        s += rect(7, 24, 44, 32, "url(#cloth)", 8, 'filter="url(#soft)"')
    elif style == 7:
        s += rect(4, 20, 51, 40, p[3], 4) + path("M3 18V4H55V18", stroke=p[1], width=6)
        for x in (12, 23, 35, 46):
            s += path(f"M{x} 5V18", stroke=p[1], width=3)
    elif style == 8:
        s += path("M6 9Q29 -1 52 9L55 52Q29 66 3 52Z", p[3])
        for y in (19, 27, 35, 43):
            s += path(f"M9 {y}H49", stroke=p[1], width=0.65, extra='opacity=".5"')
    else:
        s += rect(4, 15, 51, 44, "url(#cloth)", 7) + rect(4, -1, 51, 19, "url(#cloth)", 7)
        s += path("M29 3V13M10 36H49", stroke=p[3], width=0.75, extra='opacity=".5"')
    if arm:
        if style % 3 == 1:
            s += path("M0 17V55M59 17V55", stroke=p[1], width=7)
        else:
            s += rect(-3, 14, 10, 46, "url(#cloth)", 5, 'filter="url(#soft)"') + rect(
                52, 14, 10, 46, "url(#cloth)", 5, 'filter="url(#soft)"'
            )
        s += pillow(17, 24, 27, 23, -12)
    return s


def nightstand(style: int, p: tuple[str, ...]) -> str:
    if style % 5 == 0:
        s = ellipse(24, 25, 25, 25, "url(#wood)") + ellipse(24, 25, 23, 23, "url(#grain)")
    elif style % 5 == 1:
        s = wood(0, 0, 48, 46, 8) + path("M4 42H44", stroke=p[1], width=2)
    elif style % 5 == 2:
        s = wood(0, 0, 49, 44, 1) + wood(0, -4, 49, 6, 1)
    elif style % 5 == 3:
        s = path("M0 5H48V44H0Z", p[3], p[1], 1) + rect(0, 42, 48, 4, "url(#metal)", 1)
    else:
        s = path("M4 0H44L51 39Q24 52 -3 39Z", "url(#wood)")
    s += ellipse(31, 18, 11, 11, p[3], 'filter="url(#soft)"') + ellipse(31, 18, 4, 4, p[0])
    s += rect(6, 26, 14, 17, p[2], 1) + path("M8 30H18M8 33H16", stroke=p[3], width=0.7)
    return s


def plant(style: int, p: tuple[str, ...]) -> str:
    s = ellipse(35, 37, 19, 19, p[3], 'filter="url(#soft)"') + ellipse(35, 37, 15, 15, "#554e3e")
    count = (8, 11, 7, 14, 9)[style % 5]
    for i in range(count):
        angle = i * 137.5 + style * 17
        length = 20 + (i * 13 + style * 3) % 16
        width = 4 + style % 4
        d = (
            f"M35 37Q{35 - width * 2} {37 - length / 2} 35 {37 - length}"
            f"Q{35 + width * 2} {37 - length / 2} 35 37Z"
        )
        s += (
            f'<g transform="rotate({angle} 35 37)">'
            + path(d, ("#49664b", "#71885c", "#5c794e", "#869368")[i % 4])
            + path(f"M35 37V{40 - length}", stroke="#b2bd8c", width=0.55, extra='opacity=".6"')
            + "</g>"
        )
    return s


def assets(n: int, p: tuple[str, ...]) -> list[str]:
    bed_style = n % 10
    desk_style = 10 if n + 51 == 92 else (n * 3 + n // 10) % 10
    store_style = (n * 7 + n // 10) % 10
    seat_style = (n * 9 + n // 10 * 2) % 10
    return [
        bed(bed_style, n, p),
        desk(desk_style, n, p),
        storage(store_style, 155, 61, 2 + n % 2, p),
        storage((store_style + 3) % 10, 108, 48, 2, p),
        shelf(n % 10, p),
        chair(seat_style, p),
        chair((seat_style + 3) % 10, p, True),
        nightstand(n % 10, p),
        plant(n % 10, p),
    ]


def svg(body: str, p: tuple[str, ...], n: int, title: str, width: int, height: int) -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}"><title>{title}</title>' + defs(p, n) + body + "</svg>"
    )


def furniture(items: list[str], p: tuple[str, ...], n: int) -> str:
    body = rect(0, 0, 1200, 900, "#f6f7f4")
    slots = [
        (92, 82, 1.35),
        (375, 95, 1.65),
        (810, 105, 1.7),
        (93, 450, 1.7),
        (400, 400, 1.5),
        (660, 426, 1.9),
        (943, 411, 2.15),
        (140, 714, 1.65),
        (471, 700, 1.7),
    ]
    labels = [
        "Bett",
        "Schreibtisch",
        "Schrank",
        "Kommode",
        "Regal",
        "Stuhl",
        "Sessel",
        "Nachttisch",
        "Pflanze",
    ]
    heights = [232, 103, 70, 56, 135, 72, 76, 57, 79]
    for item, (x, y, scale), label, height in zip(items, slots, labels, heights, strict=True):
        body += group(item, x, y, scale, 'filter="url(#shadow)"')
        body += (
            f'<text x="{x}" y="{y + height * scale + 16}" '
            f'font-family="Arial,sans-serif" font-size="16" fill="#59605a">{label}</text>'
        )
    body += (
        '<text x="790" y="771" font-family="Arial,sans-serif" '
        f'font-size="28" fill="#343d38">{NAMES[n]}</text>'
    )
    body += (
        '<text x="790" y="803" font-family="Arial,sans-serif" '
        'font-size="15" fill="#747d75">Material und Konstruktion</text>'
    )
    return svg(body, p, n, NAMES[n], 1200, 900)


def room(items: list[str], p: tuple[str, ...], n: int) -> str:
    body = rect(0, 0, 800, 760, "#f1f3f0") + rect(
        70, 52, 660, 650, "url(#floor)", 1, 'filter="url(#shadow)"'
    )
    body += path("M70 702V52H730V702H260M70 702H157", stroke="#c1c3ba", width=12)
    body += path("M77 695V60H723V695H260M77 695H157", stroke="#fafbf5", width=3)
    body += rect(342, 45, 189, 14, "#eaf1f0", 1, 'stroke="#a9b5b4" stroke-width="2"')
    body += path("M347 48H526M404 48V57M467 48V57", stroke="#9bafae", width=1)
    body += path("M161 701V611M161 611A90 90 0 0 1 251 701", stroke="#a2a89d", width=1.5)
    body += path("M350 65L520 65L594 327L404 348Z", "#fffef1", extra='opacity=".15"')
    layout = n // 10
    positions = [
        [
            (101, 100, 1.05),
            (474, 551, 1.15),
            (531, 80, 1.1),
            (96, 405, 1.1),
            (660, 208, 1),
            (532, 451, 1),
            (356, 361, 1.2),
            (289, 108, 1),
            (617, 365, 1),
        ],
        [
            (108, 355, 1.05),
            (111, 90, 1.15),
            (520, 83, 1.12),
            (533, 601, 1.1),
            (658, 218, 1),
            (170, 224, 1),
            (421, 410, 1.2),
            (300, 363, 1),
            (582, 450, 1),
        ],
        [
            (494, 91, 1.05),
            (110, 93, 1.15),
            (300, 600, 1.1),
            (102, 418, 1.1),
            (661, 433, 1),
            (169, 214, 1),
            (410, 408, 1.2),
            (423, 105, 1),
            (581, 568, 1),
        ],
        [
            (101, 102, 1.05),
            (480, 363, 1.15),
            (482, 84, 1.1),
            (315, 600, 1.1),
            (661, 519, 1),
            (536, 479, 1),
            (322, 415, 1.2),
            (289, 107, 1),
            (586, 219, 1),
        ],
        [
            (486, 335, 1.05),
            (112, 90, 1.15),
            (501, 84, 1.1),
            (290, 603, 1.1),
            (104, 354, 1),
            (170, 221, 1),
            (294, 402, 1.2),
            (670, 348, 1),
            (381, 208, 1),
        ],
    ][layout]
    rug_x, rug_y = ((285, 290), (322, 351), (300, 330), (284, 346), (255, 326))[layout]
    if n % 3 == 0:
        body += ellipse(rug_x + 90, rug_y + 88, 125, 111, p[3], 'opacity=".66"')
    else:
        body += rect(rug_x - 8, rug_y - 10, 239, 218, p[3], 3, 'opacity=".68"')
        for i in range(7):
            body += path(
                f"M{rug_x - 2} {rug_y + 16 + i * 27}h224",
                stroke=p[1],
                width=0.6,
                extra='opacity=".16"',
            )
    for item, (x, y, scale) in zip(items, positions, strict=True):
        body += group(item, x, y, scale, 'filter="url(#shadow)"')
    body += (
        '<text x="75" y="742" font-family="Arial,sans-serif" '
        f'font-size="18" fill="#48524a">{NAMES[n]}</text>'
    )
    return svg(body, p, n, NAMES[n] + " — Zimmerstudie", 800, 760)


def validate(text: str) -> None:
    root = ET.fromstring(text)
    ids = [node.attrib["id"] for node in root.iter() if "id" in node.attrib]
    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate SVG ids")
    for node in root.iter():
        for key in ("width", "height", "rx", "ry"):
            val = node.attrib.get(key, "")
            if val and not val.endswith("%") and float(val) < 0:
                raise ValueError(f"Negative {key}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    manifest: list[dict[str, str]] = []
    for n, name in enumerate(NAMES):
        design_id = f"{51 + n:03d}"
        folder = args.output / design_id
        folder.mkdir(parents=True, exist_ok=True)
        palette = PALETTES[(n * 3 + n // 10) % 10]
        items = assets(n, palette)
        for filename, content in (
            ("room.svg", room(items, palette, n)),
            ("furniture.svg", furniture(items, palette, n)),
        ):
            validate(content)
            (folder / filename).write_text(content, encoding="utf-8")
        description = (
            f"{BED_IDEAS[n % 10]}; {DESK_IDEAS[(n * 3 + n // 10) % 10]}. "
            "Eigenstaendige Stauraumfronten, Sitzkonstruktion und Alltagsdetails."
        )
        if n + 51 == 92:
            description = f"{BED_IDEAS[n % 10]}; schlichter rechteckiger Schreibtisch."
        manifest.append(
            {
                "id": design_id,
                "name": name,
                "description": description,
                "room": f"{design_id}/room.svg",
                "furniture": f"{design_id}/furniture.svg",
            }
        )
    (args.output / "manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(f"Generated and validated {len(manifest)} designs / {2 * len(manifest)} SVGs.")


if __name__ == "__main__":
    main()
