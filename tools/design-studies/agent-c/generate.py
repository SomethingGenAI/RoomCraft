"""Fifty individually specified room studies; Python standard library only."""

from __future__ import annotations

import argparse
import json
import math
from html import escape
from pathlib import Path
from xml.etree import ElementTree as ET

# Each row is a separately composed construction brief, not a color permutation.
# name / bed / desk / storage / shelf / seating / palette / composition
BRIEFS = [
    ("Eschenrahmen", 0, 0, 0, 0, 0, 0, 0),
    ("Schreibtisch am Erker", 1, 1, 1, 1, 1, 1, 1),
    ("Birke auf Kufen", 2, 2, 2, 2, 2, 2, 2),
    ("Altbau mit Sekretär", 3, 3, 3, 3, 3, 3, 3),
    ("Weiche Ecke", 4, 4, 4, 4, 4, 4, 4),
    ("Werkbank und Leinen", 5, 5, 5, 0, 5, 5, 0),
    ("Wiener Geflecht", 6, 6, 6, 1, 6, 6, 1),
    ("Studentische Nische", 7, 7, 7, 2, 7, 7, 2),
    ("Runde Kanten", 8, 8, 8, 3, 8, 0, 3),
    ("Stahl und Baumwolle", 9, 9, 9, 4, 9, 1, 4),
    ("Schubladenpodest", 10, 10, 0, 5, 2, 2, 1),
    ("Fensterbankstudio", 11, 11, 1, 6, 4, 3, 2),
    ("Spindel und Linoleum", 12, 12, 2, 7, 6, 4, 3),
    ("Helles Klappmöbel", 13, 13, 3, 8, 8, 5, 4),
    ("Polsterbucht", 14, 14, 4, 9, 0, 6, 0),
    ("Offene Garderobe", 0, 6, 5, 6, 3, 7, 2),
    ("Schwebender Arbeitsplatz", 1, 12, 6, 7, 5, 0, 3),
    ("Sprossen im Sonnenlicht", 2, 4, 7, 8, 7, 1, 4),
    ("Kassetten und Stahlrohr", 3, 9, 8, 9, 9, 2, 0),
    ("Bouclé und Zarge", 4, 0, 9, 5, 1, 3, 1),
    ("Diagonal furniert", 5, 8, 2, 4, 6, 4, 3),
    ("Tisch mit Rückbord", 6, 3, 3, 5, 8, 5, 4),
    ("Stauraumbett im Alltag", 7, 10, 4, 6, 0, 6, 0),
    ("Nussbaum mit Rundstützen", 8, 14, 5, 7, 2, 7, 1),
    ("Metallbett am Bogen", 9, 1, 6, 8, 4, 0, 2),
    ("Flacher Tatami-Rahmen", 10, 7, 7, 9, 7, 1, 4),
    ("Geteiltes Kopfteil", 11, 2, 8, 0, 9, 2, 0),
    ("Sprossenbett und Freiform", 12, 4, 9, 1, 1, 3, 1),
    ("Lesebank mit Klapptisch", 13, 13, 0, 2, 3, 4, 2),
    ("Textile Wand", 14, 5, 1, 3, 5, 5, 3),
    ("Einfacher Kiefernbau", 0, 11, 4, 8, 8, 6, 4),
    ("Kork und Rohrgestell", 1, 9, 5, 9, 0, 7, 0),
    ("Bett mit Seitenablagen", 2, 14, 6, 0, 2, 0, 1),
    ("Archivzimmer", 3, 10, 7, 1, 4, 1, 2),
    ("Weicher Rücken, harte Kante", 4, 7, 8, 2, 6, 2, 3),
    ("Gerundete Werkbank", 5, 1, 9, 3, 9, 3, 4),
    ("Geflecht mit Ausleger", 6, 12, 0, 4, 1, 4, 0),
    ("Kommodenbett und Böcke", 7, 5, 1, 5, 3, 5, 1),
    ("Geschwungene Holzschale", 8, 4, 2, 6, 5, 6, 2),
    ("Ruhiges Rohrbett", 9, 8, 3, 7, 7, 7, 3),
    ("Podest mit Ablagebrücke", 10, 3, 8, 2, 0, 0, 4),
    ("Zwei schmale Polster", 11, 6, 9, 3, 2, 1, 0),
    ("Stäbe und Schubladen", 12, 10, 0, 4, 4, 2, 1),
    ("Tagesbett am Fenster", 13, 11, 1, 5, 6, 3, 2),
    ("Kokon mit Winkeltisch", 14, 2, 2, 6, 8, 4, 3),
    ("Wohnliches Stecksystem", 0, 13, 3, 7, 5, 5, 4),
    ("Lamellen und Halbrund", 1, 6, 4, 8, 7, 6, 0),
    ("Kreuzrahmenatelier", 2, 0, 5, 9, 9, 7, 1),
    ("Kassetten im kleinen Zimmer", 3, 14, 6, 0, 1, 0, 2),
    ("Gepolsterter Alltag", 4, 12, 7, 1, 3, 1, 3),
]

PALETTES = [
    ("#c6a575", "#765b3c", "#76838a", "#e9e3d8", "#d8cbb5"),
    ("#b58c63", "#684b36", "#72806d", "#ede7d9", "#c9bba5"),
    ("#d7bd93", "#8d7252", "#a27f73", "#f1e9df", "#e0d4bd"),
    ("#997559", "#4e3b30", "#54778a", "#e5e2d9", "#c7b9a2"),
    ("#c9b894", "#81715a", "#b3a36a", "#eee9df", "#d7d0bc"),
    ("#b39a79", "#685844", "#72737f", "#e9e6df", "#c9c4b8"),
    ("#d0b38b", "#8f714c", "#777d5d", "#f0e9d8", "#ded0b7"),
    ("#a98c75", "#665242", "#977c7d", "#e8e4de", "#cbbcac"),
]

BED_NOTES = [
    "Massivholzrahmen mit durchgehendem Kopfbrett",
    "Lamellenkopfteil mit schmalen senkrechten Fugen",
    "breiter Bettplattform mit integrierten Seitenablagen",
    "zweifeldigem Kassettenkopfteil",
    "weich gerundetem und vertikal abgestepptem Polsterkopfteil",
    "diagonal gefügtem Holzbrett am Kopfende",
    "gerahmtem Geflechtkopfteil",
    "Stauraumbett mit seitlich sichtbaren Schubladengriffen",
    "flach geschwungenem Holzrücken",
    "dünnem Metallrohrbett mit senkrechten Stäben",
    "flachem Podestbett mit breitem Rand und Schubladen",
    "zwei getrennten Polstersegmenten vor einem Holzrücken",
    "Sprossenkopfteil und schlankem dunklem Bettrahmen",
    "Tagesbett mit seitlicher Lehne und gepolstertem Fußende",
    "umschließendem Polsterkopfteil mit kurzen Seitenflügeln",
]
DESK_NOTES = [
    "kantige Holzplatte auf gespreizten Böcken",
    "stark gerundete Kapselplatte",
    "Winkelplatte mit rechtem Rücklauf",
    "Sekretärplatte mit rückwärtigen Ablagekästen",
    "organische Platte mit flacher konkaver Arbeitskante",
    "breite Werkbankplatte auf sichtbaren A-Böcken",
    "asymmetrische Platte mit halbrundem rechten Ende",
    "eingelassenes Linoleum und ausgesparte Vorderkante",
    "achteckige Holzfassung mit heller Einlage",
    "abgerundete dünne Platte auf Stahlkufen",
    "rechteckige Platte auf zwei Schubladencontainern",
    "lange schmale Fensterbankplatte mit Ablagebord",
    "Linoleumplatte mit offenem Stahlbügel-Unterbau",
    "fünfeckiger seitlicher Klappflügel mit sichtbaren Scharnieren",
    "weich gerundete Platte über zwei runden Stützen",
]


def rect(x: float, y: float, w: float, h: float, fill: str, r: float = 0, extra: str = "") -> str:
    return (
        f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" rx="{r:g}" fill="{fill}" {extra}/>'
    )


def path(
    d: str, fill: str = "none", stroke: str = "none", width: float = 1, extra: str = ""
) -> str:
    return f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{width}" {extra}/>'


def circle(x: float, y: float, r: float, fill: str, extra: str = "") -> str:
    return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill}" {extra}/>'


def group(content: str, x: float = 0, y: float = 0, scale: float = 1, extra: str = "") -> str:
    return f'<g transform="translate({x} {y}) scale({scale})" {extra}>{content}</g>'


def defs(p: tuple[str, ...], seed: int) -> str:
    wood, dark, cloth, white, floor = p
    return f'''<defs>
<filter id="shadow" x="-30%" y="-30%" width="170%" height="180%">
<feDropShadow dx="1.5" dy="3" stdDeviation="2.6" flood-color="#29251f" flood-opacity=".22"/>
</filter>
<filter id="soft">
<feDropShadow dx="0" dy="1" stdDeviation="1.2" flood-opacity=".22"/>
</filter>
<linearGradient id="wood" x2="1" y2=".12">
<stop stop-color="{wood}"/>
<stop offset=".45" stop-color="{floor}"/>
<stop offset="1" stop-color="{wood}"/>
</linearGradient>
<linearGradient id="cloth" x2=".1" y2="1">
<stop stop-color="{white}"/>
<stop offset=".12" stop-color="{cloth}"/>
<stop offset=".8" stop-color="{cloth}"/>
<stop offset="1" stop-color="{dark}"/>
</linearGradient>
<radialGradient id="pillow" cx=".45" cy=".35" r=".75">
<stop stop-color="#fffdf5"/>
<stop offset=".65" stop-color="{white}"/>
<stop offset="1" stop-color="#b5b1a6"/>
</radialGradient>
<pattern id="grain" width="29" height="120" patternUnits="userSpaceOnUse">
<path d="M3 0Q0 45 4 120M12 0Q19 70 11 120M25 0Q20 60 26 120" fill="none"
stroke="{dark}" opacity=".15" stroke-width=".6"/>
<path d="M14 0Q20 50 15 120" fill="none" stroke="#fff" opacity=".2" stroke-width=".7"/>
</pattern>
<pattern id="weave" width="3" height="3" patternUnits="userSpaceOnUse">
<path d="M0 1H3M1 0V3" stroke="#fff" stroke-width=".3" opacity=".16"/>
</pattern>
<pattern id="cane" width="5" height="5" patternUnits="userSpaceOnUse">
<rect width="5" height="5" fill="{wood}"/>
<path d="M0 0L5 5M0 5L5 0" stroke="{dark}" stroke-width=".5"/>
<circle cx="2.5" cy="2.5" r=".7" fill="{dark}"/>
</pattern>
<pattern id="floor" width="130" height="24" patternUnits="userSpaceOnUse">
<rect width="130" height="24" fill="{floor}"/>
<path d="M0 0H130M0 24H130M65 0V12M0 12H130M20 12V24"
stroke="{dark}" stroke-width=".5" opacity=".2"/>
<path d="M0 5Q60 8 130 3M0 20Q80 14 130 19" stroke="{dark}" fill="none" opacity=".09"/>
</pattern>
</defs>'''


def timber(x: float, y: float, w: float, h: float, r: float = 1) -> str:
    return rect(x, y, w, h, "url(#wood)", r) + rect(x, y, w, h, "url(#grain)", r)


def bed(mode: int, p: tuple[str, ...], index: int) -> str:
    wood, dark, cloth, white, _ = p
    s = timber(5, 12, 116, 188, 3)
    if mode in (2, 10):
        s = timber(0, 12, 128, 188, 1) + timber(0, 28, 128, 5)
    if mode in (7, 10):
        for y in (52, 112, 165):
            s += rect(1, y, 5, 30, dark, 1) + rect(121, y, 5, 30, dark, 1)
    if mode == 0:
        s += timber(0, 0, 126, 20, 2) + rect(5, 4, 116, 2, "#fff", 0, 'opacity=".2"')
    elif mode == 1:
        s += timber(0, 0, 126, 21, 2)
        for x in range(5, 124, 6):
            s += path(f"M{x} 3V18", stroke=dark, width=2)
    elif mode == 2:
        s += timber(0, 0, 128, 17) + timber(0, 195, 128, 6)
        s += timber(-8, 20, 20, 32) + timber(116, 20, 20, 32)
    elif mode == 3:
        s += timber(0, 0, 126, 25, 2)
        for x in (7, 64):
            s += rect(x, 4, 53, 16, dark, 1) + timber(x + 2, 6, 49, 12)
    elif mode in (4, 14):
        s += rect(-1, -3, 128, 30, "url(#cloth)", 11)
        for x in range(10, 122, 18):
            s += path(f"M{x} 1V21", stroke=white, width=0.6, extra='opacity=".3"')
        if mode == 14:
            s += rect(-4, 10, 11, 60, "url(#cloth)", 5)
            s += rect(119, 10, 11, 60, "url(#cloth)", 5)
    elif mode == 5:
        s += timber(0, 0, 126, 20)
        for x in range(0, 118, 13):
            s += path(f"M{x} 19l17 -17", stroke=dark, width=0.7)
    elif mode == 6:
        s += timber(0, -2, 126, 27, 8) + rect(5, 3, 116, 17, "url(#cane)", 5)
    elif mode in (8, 11):
        s += path("M0 22V10Q63 -12 126 10V22Z", "url(#wood)")
        if mode == 11:
            s += rect(5, 2, 55, 22, "url(#cloth)", 5)
            s += rect(66, 2, 55, 22, "url(#cloth)", 5)
    elif mode in (9, 12):
        s = rect(4, 12, 118, 188, dark, 6)
        s += path("M1 25V5Q1 0 7 0H119Q125 0 125 5V25", stroke=dark, width=3)
        for x in range(12, 120, 11):
            s += path(f"M{x} 1V20", stroke=wood if mode == 12 else dark, width=3)
    elif mode == 13:
        s += rect(0, 0, 126, 17, "url(#cloth)", 4)
        s += rect(0, 8, 8, 190, "url(#cloth)", 3)
        s += rect(0, 190, 126, 12, "url(#cloth)", 4)
    s += rect(10, 23, 106, 170, "url(#pillow)", 9, 'filter="url(#soft)"')
    pillows = 1 if index % 4 == 0 else 2
    for j in range(pillows):
        x, w = (27, 72) if pillows == 1 else (14 + j * 50, 46)
        s += rect(x, 28, w, 35, "url(#pillow)", 7, 'filter="url(#soft)"')
        s += path(f"M{x + 4} 34Q{x + w / 2} 29 {x + w - 4} 34", stroke=white, width=0.8)
    s += path("M10 73Q62 68 116 74L115 184Q66 194 11 183Z", "url(#cloth)")
    s += path("M10 73Q62 68 116 74L116 89Q65 84 10 89Z", cloth)
    for x in (18, 38, 77, 103):
        s += path(f"M{x} 93q-5 37 2 78", stroke=white, width=0.9, extra='opacity=".2"')
        s += path(f"M{x + 2} 94q-4 36 2 77", stroke=dark, width=1.5, extra='opacity=".09"')
    s += rect(11, 90, 104, 93, "url(#weave)", 2)
    if index % 3 != 1:
        s += path("M8 152Q66 159 118 151L119 174Q65 182 8 174Z", white)
        for y in (157, 162, 167, 172):
            s += path(f"M9 {y}Q63 {y + 6} 118 {y}", stroke=wood, width=0.5)
        for x in range(10, 119, 4):
            s += path(f"M{x} 175v4", stroke=white, width=0.8)
    return s


DESK_PATHS = [
    "M3 0H137Q140 0 140 3V62H0V3Q0 0 3 0Z",
    "M20 0H120Q140 0 140 20V43Q140 63 120 63H20Q0 63 0 43V20Q0 0 20 0Z",
    "M0 0H140V95H104V62H0Z",
    "M0 0H140V65H0Z",
    "M12 0Q70 -7 132 3Q149 24 136 56Q116 71 92 56Q66 43 40 61Q1 77 0 35Q0 8 12 0Z",
    "M0 0H140V64H0Z",
    "M0 0H113Q148 0 148 32Q148 64 113 64H0Z",
    "M0 0H140V64H92V54H48V64H0Z",
    "M12 0H128L140 12V52L128 64H12L0 52V12Z",
    "M5 0H135Q140 0 140 5V59Q140 64 135 64H5Q0 64 0 59V5Q0 0 5 0Z",
    "M0 0H140V67H0Z",
    "M0 0H154V45Q78 57 0 45Z",
    "M0 0H145V57H0Z",
    "M0 0H100L139 16V52L100 67H0Z",
    "M16 0H124Q140 0 140 16V48Q140 64 124 64H16Q0 64 0 48V16Q0 0 16 0Z",
]


def desk(mode: int, p: tuple[str, ...], index: int) -> str:
    wood, dark, _, white, _ = p
    s = ""
    if mode in (0, 5):
        for x in (13, 117):
            s += path(f"M{x} -3l-7 73M{x + 7} -3l7 73", stroke=dark, width=4)
    elif mode in (9, 12):
        s += path("M3 -3V72H28M137 -3V72H112", stroke="#5d6466", width=3)
    elif mode in (10, 2):
        s += timber(4, 6, 32, 68) + timber(106, 6, 31, 68)
        s += path("M10 70H29M112 70H130", stroke=dark, width=2)
    elif mode == 14:
        s += circle(23, 53, 16, dark) + circle(118, 53, 16, dark)
    s += path(DESK_PATHS[mode], "url(#wood)", dark, 0.7)
    s += path(DESK_PATHS[mode], "url(#grain)")
    if mode in (3, 11):
        s += timber(0, 0, 140, 11) + path("M0 12H140", stroke=dark, width=1)
        for x in (3, 105):
            s += timber(x, 2, 32, 17) + path(f"M{x + 8} 16h16", stroke=dark, width=1)
    if mode in (7, 12):
        s += rect(4, 4, 132, 45, "#6e7971", 1)
    if mode == 8:
        s += path("M12 4H128L136 12V50L128 59H12L4 50V12Z", "#e3ddd2")
    if mode == 13:
        s += path("M101 0V65", stroke=dark, width=1)
        s += rect(100, 8, 3, 7, "#888c89") + rect(100, 49, 3, 7, "#888c89")
    # Everyday desk objects, with real edge thickness and small cast shadows.
    s += rect(43, 14, 48, 32, "#7d8583", 2, 'filter="url(#soft)"')
    s += rect(45, 16, 44, 21, "#28373c", 1)
    s += path("M45 16H89L45 37Z", "#455963")
    for y in (39, 42):
        for x in range(47, 88, 5):
            s += rect(x, y, 3, 2, "#c4c9c4", 0.4)
    s += rect(62, 44, 12, 2, "#bdc1bb", 0.5)
    s += group(
        rect(0, 0, 19, 26, white, 0.7) + path("M4 5H14M4 9H15M4 13H12", stroke=wood),
        13,
        26,
        extra='transform-origin="23 39"',
    )
    s += circle(119, 24, 6, white, 'filter="url(#soft)"') + circle(119, 24, 4, "#897351")
    s += path("M125 21q6 3 0 6", stroke=white, width=2)
    if index % 2:
        s += path("M99 18l6 23", stroke=dark, width=1.4)
    return s


def storage(mode: int, p: tuple[str, ...], small: bool = False) -> str:
    wood, dark, _, white, _ = p
    w, h = (87, 43) if small else (132, 56)
    s = rect(3, h - 1, w - 6, 4, dark, 1) + timber(0, 0, w, h, 2)
    count = 3 if mode in (1, 5, 8) else 2
    for j in range(count):
        x, cw = 3 + j * (w - 6) / count, (w - 6) / count - 2
        fill = "url(#wood)"
        if mode in (2, 7):
            fill = white
        if mode == 6:
            fill = "url(#cane)"
        if mode == 9 and j == 0:
            fill = "#b4c6c7"
        s += rect(x, 3, cw, h - 6, fill, 1, f'stroke="{dark}" stroke-width=".45"')
        if mode in (0, 3):
            s += rect(
                x + 4,
                7,
                cw - 8,
                h - 14,
                "none",
                1,
                f'stroke="{dark}" stroke-opacity=".4" stroke-width=".7"',
            )
        if mode in (1, 8):
            for dx in range(5, int(cw) - 2, 5):
                s += path(f"M{x + dx} 6V{h - 6}", stroke=dark, width=0.6)
        if mode == 5:
            s += rect(x + 2, 6, cw - 4, h - 13, dark)
            for k in range(5):
                s += rect(
                    x + 4 + k * (cw - 8) / 5,
                    9,
                    (cw - 10) / 5,
                    h - 20,
                    (wood, white, "#7e8d92", "#847461", "#9b9f82")[k],
                )
        elif mode == 4:
            for y in range(11, h - 4, 11):
                s += path(f"M{x + 1} {y}h{cw - 2}", stroke=dark, width=0.6)
                s += path(f"M{x + cw / 2 - 5} {y + 5}h10", stroke=dark, width=1.3)
        elif mode in (2, 9):
            s += circle(x + cw - 5, h - 9, 1.7, dark)
        else:
            s += rect(x + cw / 2 - 7, h - 10, 14, 1.7, dark, 0.8)
    return s


def shelf(mode: int, p: tuple[str, ...]) -> str:
    wood, dark, _, white, _ = p
    s = timber(0, 0, 43, 132, 1)
    if mode in (2, 7):
        s = path("M2 -2V135M41 -2V135", stroke="#636968", width=3)
    levels = 3 + mode % 3
    height = 124 / levels
    for j in range(levels):
        y = 4 + j * height
        s += rect(4, y, 35, height - 4, dark, 0.5)
        if mode in (4, 9) and j % 2 == 0:
            s += rect(7, y + 3, 29, height - 9, "url(#cane)", 1)
            s += rect(17, y + 7, 9, 2, dark, 1)
        else:
            for k in range(5):
                s += rect(
                    6 + k * 6,
                    y + 3 + k % 2,
                    4,
                    height - 11,
                    (white, "#8a6e57", "#728080", wood, "#a5a18e")[k],
                    0.4,
                )
        s += timber(0, y + height - 3, 43, 3)
        if mode in (1, 6):
            s += timber(20, y, 2, height)
    if mode in (3, 8):
        s += timber(-3, 0, 4, 132) + timber(42, 0, 4, 132)
    return s


def seat(mode: int, p: tuple[str, ...], armchair: bool = False) -> str:
    wood, dark, cloth, white, _ = p
    s = ""
    if mode in (0, 5):
        s += path("M9 10L4 69M55 10L60 69", stroke=dark, width=4)
    if mode in (2, 7):
        for angle in range(0, 360, 72):
            x = 32 + math.cos(math.radians(angle)) * 29
            y = 35 + math.sin(math.radians(angle)) * 29
            s += path(f"M32 35L{x:.2f} {y:.2f}", stroke="#737b7c", width=3)
            s += circle(x, y, 3, "#42494b")
    if mode in (3, 8):
        s += path("M4 7V66H17M60 7V66H47", stroke="#8a9190", width=3)
    radius = (4, 14, 8, 3, 24, 6, 18, 7, 20, 2)[mode]
    s += rect(5, 12, 54, 51, "url(#cloth)", radius, 'filter="url(#soft)"')
    if mode in (1, 6):
        s += rect(9, 15, 46, 44, "url(#cane)", radius)
    else:
        s += rect(10, 21, 44, 35, "url(#weave)", max(1, radius - 4))
        s += path("M12 52Q32 58 52 52", stroke=white, width=0.7, extra='opacity=".5"')
    s += rect(
        4,
        1,
        56,
        20,
        "url(#wood)" if mode in (0, 5, 6) else "url(#cloth)",
        max(2, radius),
        'filter="url(#soft)"',
    )
    s += path("M10 6Q32 2 54 6", stroke=white, width=0.8, extra='opacity=".45"')
    if armchair or mode in (3, 8):
        armfill = "url(#wood)" if mode in (0, 3, 5, 8) else "url(#cloth)"
        s += rect(0, 15, 11, 48, armfill, 5, 'filter="url(#soft)"')
        s += rect(53, 15, 11, 48, armfill, 5, 'filter="url(#soft)"')
    if armchair:
        s += group(
            rect(0, 0, 25, 23, "url(#pillow)", 5, 'filter="url(#soft)"'),
            21,
            29,
            extra='style="transform-box:fill-box"',
        )
    return s


def nightstand(mode: int, p: tuple[str, ...]) -> str:
    _, dark, _, white, _ = p
    if mode % 3 == 0:
        s = circle(22, 23, 22, "url(#wood)") + circle(22, 23, 20, "url(#grain)")
    elif mode % 3 == 1:
        s = timber(0, 0, 44, 45, 2) + path("M4 39H40", stroke=dark, width=0.7)
        s += rect(16, 40, 12, 2, dark, 1)
    else:
        s = timber(0, 0, 44, 45, 5) + rect(4, 4, 36, 36, white, 3)
    s += circle(28, 17, 8, "#b7b2a1", 'filter="url(#soft)"')
    s += circle(28, 17, 6, white) + circle(28, 17, 2, "#b79a6e")
    s += rect(7, 25, 12, 14, "#8b8777", 1) + path("M9 28h8M9 30h6", stroke=white, width=0.6)
    return s


def plant(mode: int) -> str:
    s = circle(35, 36, 20, "#b5a18b", 'filter="url(#soft)"') + circle(35, 36, 16, "#494837")
    leaves = (9, 14, 6, 11, 8)[mode % 5]
    for j in range(leaves):
        angle = j * 137.5
        length = 22 + (j * 7) % 12
        width = 5 + mode % 4
        leaf = path(
            f"M35 36C{35 - width} 28 {35 - width} {36 - length} 35 {36 - length}"
            f"C{35 + width} {36 - length + 4} {35 + width} 27 35 36",
            ("#4d6a45", "#718958", "#557849", "#809568")[j % 4],
        )
        leaf += path(f"M35 35V{39 - length}", stroke="#b4bf86", width=0.6)
        s += f'<g transform="rotate({angle} 35 36)">{leaf}</g>'
    return s


def pieces(row: tuple, index: int) -> dict[str, str]:
    _, b, d, c, sh, se, palette, _ = row
    p = PALETTES[palette]
    desktop = desk(d, p, index)
    if index + 101 in (134, 149):
        desktop = group(desktop, 14, 7, 0.8)
    return {
        "Bett": bed(b, p, index),
        "Schreibtisch": desktop,
        "Schrank": storage(c, p),
        "Kommode": storage((c + 4) % 10, p, True),
        "Regal": shelf(sh, p),
        "Stuhl": seat(se, p),
        "Sessel": seat((se + 3) % 10, p, True),
        "Nachttisch": nightstand(b, p),
        "Pflanze": plant(index),
    }


def document(
    title: str, content: str, p: tuple[str, ...], index: int, w: int = 1000, h: int = 800
) -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
        f'viewBox="0 0 {w} {h}" role="img"><title>{escape(title)}</title>'
        f"{defs(p, index)}{content}</svg>"
    )


def furniture_sheet(row: tuple, index: int, items: dict[str, str]) -> str:
    s = rect(0, 0, 1200, 900, "#fafaf8")
    placements = [
        ("Bett", 80, 65, 1.65),
        ("Schreibtisch", 420, 120, 1.9),
        ("Schrank", 835, 120, 2.0),
        ("Kommode", 100, 540, 2.0),
        ("Regal", 415, 460, 1.9),
        ("Stuhl", 610, 500, 1.8),
        ("Sessel", 830, 490, 2.5),
        ("Nachttisch", 90, 740, 1.8),
        ("Pflanze", 1050, 675, 1.6),
    ]
    for name, x, y, scale in placements:
        s += group(items[name], x, y, scale, 'filter="url(#shadow)"')
    # Names sit beside objects; furniture itself carries no numbers or labels.
    labels = [
        ("Bett", 80, 425),
        ("Schreibtisch", 420, 330),
        ("Schrank", 835, 270),
        ("Kommode", 100, 665),
        ("Regal", 415, 750),
        ("Stuhl", 610, 665),
        ("Sessel", 830, 705),
        ("Nachttisch", 90, 855),
        ("Pflanze", 1045, 825),
    ]
    for label, x, y in labels:
        s += (
            f'<text x="{x}" y="{y}" fill="#626862" font-family="Arial" '
            f'font-size="16">{label}</text>'
        )
    return document(row[0] + " – Möbelübersicht", s, PALETTES[row[6]], index, 1200, 900)


def room(row: tuple, index: int, items: dict[str, str]) -> str:
    p = PALETTES[row[6]]
    s = rect(0, 0, 1000, 800, "#f8f8f5")
    s += rect(46, 43, 908, 710, "#61655f", 3, 'filter="url(#shadow)"')
    s += rect(57, 54, 886, 688, "url(#floor)")
    s += rect(59, 56, 882, 684, "none", 0, 'stroke="#f6f1e6" stroke-width="6"')
    s += rect(507, 41, 315, 13, "#9cb6ba", 1) + rect(512, 44, 305, 6, "#e2edf0")
    s += path("M664 44v7", stroke="#7c969b", width=2)
    s += rect(559, 64, 230, 12, "#eeede4", 2)
    for x in range(566, 783, 7):
        s += path(f"M{x} 67v6", stroke="#c5c6b8", width=2)
    s += path("M511 78L794 78L930 335L610 335Z", "#ffffff", extra='opacity=".10"')
    if row[7] % 2:
        s += rect(338, 287, 285, 328, p[3], 3, 'opacity=".84"')
        for x in range(346, 619, 8):
            s += path(f"M{x} 291v318", stroke=p[0], width=0.6, extra='opacity=".4"')
    else:
        s += '<ellipse cx="470" cy="420" rx="172" ry="149" fill="' + p[3] + '"/>'
        for r in range(10, 146, 6):
            s += (
                f'<ellipse cx="470" cy="420" rx="{r * 1.15}" ry="{r}" fill="none" '
                f'stroke="{p[0]}" opacity=".3" stroke-width=".6"/>'
            )
    layouts = [
        [
            ("Bett", 95, 98, 1.8),
            ("Nachttisch", 338, 110, 1.2),
            ("Schreibtisch", 568, 102, 2.1),
            ("Stuhl", 663, 280, 1.2),
            ("Schrank", 95, 615, 1.8),
            ("Kommode", 379, 637, 1.5),
            ("Regal", 835, 353, 1.6),
            ("Sessel", 644, 468, 2.0),
            ("Pflanze", 120, 500, 1.1),
        ],
        [
            ("Bett", 95, 105, 1.8),
            ("Nachttisch", 343, 113, 1.1),
            ("Schreibtisch", 551, 110, 2.2),
            ("Stuhl", 653, 287, 1.2),
            ("Schrank", 94, 622, 1.75),
            ("Kommode", 754, 645, 1.6),
            ("Regal", 849, 365, 1.5),
            ("Sessel", 416, 461, 1.8),
            ("Pflanze", 748, 485, 1.1),
        ],
        [
            ("Bett", 628, 365, 1.65),
            ("Nachttisch", 836, 374, 1.2),
            ("Schreibtisch", 525, 104, 2.3),
            ("Stuhl", 650, 276, 1.15),
            ("Schrank", 90, 98, 1.9),
            ("Kommode", 90, 622, 1.7),
            ("Regal", 90, 269, 1.6),
            ("Sessel", 315, 419, 1.8),
            ("Pflanze", 421, 101, 1.0),
        ],
        [
            ("Bett", 94, 109, 1.75),
            ("Nachttisch", 333, 119, 1.1),
            ("Schreibtisch", 546, 107, 2.2),
            ("Stuhl", 655, 286, 1.2),
            ("Schrank", 93, 623, 1.75),
            ("Kommode", 373, 641, 1.6),
            ("Regal", 843, 407, 1.5),
            ("Sessel", 642, 474, 1.95),
            ("Pflanze", 126, 508, 1.1),
        ],
        [
            ("Bett", 630, 360, 1.7),
            ("Nachttisch", 840, 364, 1.1),
            ("Schreibtisch", 99, 107, 2.25),
            ("Stuhl", 211, 290, 1.2),
            ("Schrank", 600, 104, 2.0),
            ("Kommode", 94, 631, 1.6),
            ("Regal", 91, 371, 1.5),
            ("Sessel", 319, 464, 1.8),
            ("Pflanze", 455, 119, 1.0),
        ],
    ]
    for name, x, y, scale in layouts[row[7]]:
        s += group(items[name], x, y, scale, 'filter="url(#shadow)"')
    s += rect(554, 735, 106, 20, "url(#floor)")
    s += path("M554 740V639", stroke=p[1], width=3)
    s += path(
        "M554 639A101 101 0 0 1 655 740",
        stroke=p[1],
        width=0.8,
        extra='stroke-dasharray="4 5" opacity=".6"',
    )
    return document(row[0] + " – Zimmer", s, p, index)


def validate(svg: str) -> None:
    root = ET.fromstring(svg)
    ids = [node.attrib["id"] for node in root.iter() if "id" in node.attrib]
    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate SVG IDs")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path(__file__).parent)
    args = parser.parse_args()
    manifest = []
    for offset, row in enumerate(BRIEFS):
        identifier = str(101 + offset)
        directory = args.output / identifier
        directory.mkdir(parents=True, exist_ok=True)
        items = pieces(row, offset)
        images = {
            "room": room(row, offset, items),
            "furniture": furniture_sheet(row, offset, items),
        }
        for kind, svg in images.items():
            validate(svg)
            (directory / f"{kind}.svg").write_text(svg, encoding="utf-8")
        manifest.append(
            {
                "id": identifier,
                "name": row[0],
                "description": f"Zimmer mit {BED_NOTES[row[1]]}; "
                f"Arbeitsplatz: {DESK_NOTES[row[2]]}. "
                "Dazu individuell abgestimmte Stauraum- und Sitzmöbel.",
                "room": f"{identifier}/room.svg",
                "furniture": f"{identifier}/furniture.svg",
            }
        )
    (args.output / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"Generated and validated {len(manifest)} designs / {len(manifest) * 2} SVGs.")


if __name__ == "__main__":
    main()
