"""Fifty individually constructed, overhead room studies. Python standard library only."""

from __future__ import annotations

import argparse
import json
from html import escape
from pathlib import Path
from xml.etree import ElementTree

NAMES = [
    "Birkenrahmen",
    "Leinenkoje",
    "Stahl und Esche",
    "Weiches Podest",
    "Studentenatelier",
    "Kleine Werkstatt",
    "Fensterbankzimmer",
    "Ruhiger Sonntag",
    "Eichenrundung",
    "Stadtzimmer",
    "Rattan und Papier",
    "Schmale Fuge",
    "Blaue Tagesdecke",
    "Lesestunde",
    "Kiefer mit Kante",
    "Walnussnest",
    "Kleiner Schreibtisch",
    "Geflochtene Lehne",
    "Kork und Baumwolle",
    "Abendlicht",
    "Helles Mietzimmer",
    "Schiebefront",
    "Kufen und Kissen",
    "Flache Plattform",
    "Ordnung im Alltag",
    "Schmaler Sekretär",
    "Bücher am Fenster",
    "Ahorn und Cord",
    "Tisch mit Nische",
    "Leises Grün",
    "Kompakte Koje",
    "Offenes Garderobenfach",
    "Runde Arbeitsecke",
    "Gesteppte Ruhe",
    "Praktischer Altbau",
    "Papierlampe",
    "Schreibplatz am Rand",
    "Wiener Geflecht",
    "Kasten und Kurve",
    "Sand und Graphit",
    "Latten und Leinen",
    "Gepolsterte Insel",
    "Metallbett im Alltag",
    "Über Eck",
    "Bücherzimmer",
    "Kiefer am Morgen",
    "Teppichinsel",
    "Polster und Stahl",
    "Organische Platte",
    "Wohnlicher Feierabend",
]

PALETTES = [
    ("#c4a574", "#e4d6bb", "#61716a", "#8b9b8b", "#ede7dd", "#ddd2bd"),
    ("#a78969", "#dcc9af", "#657789", "#9baabb", "#f1ece2", "#d2c4ac"),
    ("#b19b7c", "#e5d7c3", "#ac7563", "#c69c88", "#ede6dc", "#d8cbb7"),
    ("#82654e", "#b59a79", "#697270", "#929b96", "#e7e4dc", "#d7cdbf"),
    ("#ccb586", "#e6d6b8", "#9b955f", "#b9b38b", "#f0ecdd", "#e3d7c3"),
    ("#a59379", "#d7c5a6", "#72717e", "#a5a0ac", "#efebe4", "#ccc3b2"),
    ("#bd9b73", "#e0c6a4", "#497376", "#85a5a0", "#ebe7da", "#d6c6b0"),
    ("#ab8b6a", "#d5bd98", "#945f62", "#b48e8d", "#eee5dd", "#d6cbbd"),
    ("#c4b391", "#e4dac3", "#6e7864", "#a0aa92", "#f3efe6", "#ded6c9"),
    ("#987c5d", "#cdb291", "#526475", "#8d9dab", "#eae6df", "#cec1ad"),
]

BED_NAMES = [
    "Lattenkopfteil",
    "gerundetes Polsterkopfteil",
    "Metallrohrrahmen",
    "breites Plattformbett",
    "Bett mit Schubkasten",
    "Tagesbett mit Seitenlehne",
    "geflochtenes Kopfteil",
    "geteiltes Polsterkopfteil",
    "Kufenbett",
    "Koje mit Ablage",
]
DESK_NAMES = [
    "Bohnenplatte",
    "Tisch mit rundem Ende",
    "Schreibtisch mit Arbeitsnische",
    "Bocktisch",
    "Tisch mit abgeschrägten Ecken",
    "Sekretär mit Aufsatz",
    "zweiteilige Tischplatte",
    "schmaler ovaler Tisch",
    "Tisch mit Seitenanbau",
    "Tisch mit weich gewellter Kante",
]


def rect(x: float, y: float, w: float, h: float, fill: str, r: float = 0, extra: str = "") -> str:
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" {extra}/>'


def line(
    x: float,
    y: float,
    xx: float,
    yy: float,
    color: str = "#665a49",
    width: float = 1,
    extra: str = "",
) -> str:
    return (
        f'<path d="M{x} {y}L{xx} {yy}" fill="none" stroke="{color}" '
        f'stroke-width="{width}" {extra}/>'
    )


def path(d: str, fill: str, extra: str = "") -> str:
    return f'<path d="{d}" fill="{fill}" {extra}/>'


def ellipse(x: float, y: float, rx: float, ry: float, fill: str, extra: str = "") -> str:
    return f'<ellipse cx="{x}" cy="{y}" rx="{rx}" ry="{ry}" fill="{fill}" {extra}/>'


def group(body: str, extra: str = "") -> str:
    return f"<g {extra}>{body}</g>"


def defs(p: tuple[str, ...]) -> str:
    wood, light, cloth, accent, linen, _ = p
    return f'''<defs>
<filter id="shadow" x="-40%" y="-40%" width="180%" height="190%">
<feDropShadow dx="2" dy="5" stdDeviation="4" flood-color="#30281d" flood-opacity=".22"/>
</filter><filter id="small" x="-30%" y="-30%" width="160%" height="170%">
<feDropShadow dx="1" dy="2" stdDeviation="1.5" flood-color="#30281d" flood-opacity=".23"/>
</filter>
<linearGradient id="wood" x2="1" y2=".16"><stop stop-color="{light}"/>
<stop offset=".35" stop-color="{wood}"/><stop offset=".7" stop-color="{light}"/>
<stop offset="1" stop-color="{wood}"/></linearGradient>
<linearGradient id="cloth" x2=".2" y2="1"><stop stop-color="{accent}"/>
<stop offset=".28" stop-color="{cloth}"/><stop offset=".8" stop-color="{cloth}"/>
<stop offset="1" stop-color="{accent}"/></linearGradient>
<radialGradient id="pillow" cx="45%" cy="35%" r="70%"><stop stop-color="{linen}"/>
<stop offset=".65" stop-color="{linen}"/><stop offset="1" stop-color="#bdb8ab"/>
</radialGradient><linearGradient id="metal"><stop stop-color="#454b49"/>
<stop offset=".4" stop-color="#959891"/><stop offset=".6" stop-color="#b1b1a6"/>
<stop offset="1" stop-color="#555b58"/></linearGradient>
<pattern id="grain" width="43" height="170" patternUnits="userSpaceOnUse">
<path d="M5 0Q13 45 7 95T10 170M25 0Q17 65 29 120T27 170M38 0L34 170"
fill="none" stroke="#5d432c" stroke-opacity=".12" stroke-width=".8"/>
<path d="M16 0Q25 70 17 170" fill="none" stroke="#fff6dd" stroke-opacity=".22"/>
</pattern><pattern id="weave" width="5" height="5" patternUnits="userSpaceOnUse">
<path d="M0 1H5M1 0V5" stroke="#ffffff" stroke-opacity=".075" stroke-width=".7"/>
</pattern><pattern id="cane" width="8" height="8" patternUnits="userSpaceOnUse">
<rect width="8" height="8" fill="{light}"/>
<path d="M0 0L8 8M8 0L0 8M0 4H8M4 0V8" stroke="{wood}" stroke-width="1"/>
</pattern></defs>'''


def wood_rect(x: float, y: float, w: float, h: float, r: float = 3) -> str:
    return rect(
        x, y, w, h, "url(#wood)", r, 'stroke="#74634e" stroke-opacity=".45" stroke-width="1.2"'
    ) + rect(x + 2, y + 2, w - 4, h - 4, "url(#grain)", max(0, r - 1))


def pillow(x: float, y: float, w: float, h: float, angle: float = 0) -> str:
    body = path(
        f"M{x + 8} {y} Q{x + w / 2} {y - 4} {x + w - 7} {y + 1}"
        f"Q{x + w + 3} {y + h / 2} {x + w - 5} {y + h - 2}"
        f"Q{x + w / 2} {y + h + 5} {x + 5} {y + h}Q{x - 4} {y + h / 2} {x + 8} {y}Z",
        "url(#pillow)",
        'filter="url(#small)"',
    )
    body += path(
        f"M{x + 9} {y + 9}Q{x + w / 2} {y + 3} {x + w - 11} {y + 9}",
        "none",
        'stroke="#fff" stroke-opacity=".6"',
    )
    return group(body, f'transform="rotate({angle} {x + w / 2} {y + h / 2})"')


def bed(kind: int, textile: int, p: tuple[str, ...]) -> str:
    body = ""
    if kind == 0:
        body += wood_rect(8, 8, 244, 340, 5)
        for x in range(16, 246, 19):
            body += wood_rect(x, 0, 13, 46, 3)
    elif kind == 1:
        body += rect(3, 0, 254, 348, "url(#cloth)", 32)
        body += rect(13, 8, 234, 48, "url(#cloth)", 23, 'stroke="#fff" stroke-opacity=".2"')
    elif kind == 2:
        for x in (8, 252):
            body += rect(x - 4, 7, 8, 340, "url(#metal)", 4)
            body += ellipse(x, 8, 7, 7, "url(#metal)")
        body += rect(8, 9, 244, 7, "url(#metal)", 3)
        body += rect(8, 336, 244, 9, "url(#metal)", 3)
        for x in range(25, 250, 25):
            body += rect(x, 15, 3, 27, "url(#metal)", 1)
    elif kind == 3:
        body += wood_rect(0, 8, 260, 342, 2)
        body += wood_rect(7, 0, 246, 36, 2)
        body += line(6, 335, 254, 335, p[0], 4)
    elif kind == 4:
        body += wood_rect(6, 0, 248, 348, 5)
        for x in (16, 136):
            body += wood_rect(x, 316, 110, 30, 2)
            body += rect(x + 34, 329, 42, 4, "#655c4f", 2)
    elif kind == 5:
        body += wood_rect(0, 0, 260, 350, 8)
        body += rect(0, 2, 20, 343, "url(#cloth)", 9)
        body += rect(14, 0, 240, 26, "url(#cloth)", 10)
        body += rect(14, 324, 240, 26, "url(#cloth)", 10)
    elif kind == 6:
        body += wood_rect(6, 0, 248, 348, 12)
        body += rect(17, 7, 226, 42, "url(#cane)", 9)
        body += line(22, 28, 238, 28, p[0], 3)
    elif kind == 7:
        body += rect(3, 4, 254, 344, "url(#cloth)", 15)
        body += rect(5, 0, 122, 54, "url(#cloth)", 17)
        body += rect(132, 0, 122, 54, "url(#cloth)", 17)
        for x in (38, 91, 166, 218):
            body += ellipse(x, 24, 2, 2, p[2])
    elif kind == 8:
        body += rect(0, 22, 8, 315, "url(#metal)", 3)
        body += rect(252, 22, 8, 315, "url(#metal)", 3)
        body += wood_rect(10, 8, 240, 334, 9)
        body += wood_rect(10, 0, 240, 38, 8)
    else:
        body += wood_rect(0, 0, 260, 350, 3)
        body += wood_rect(0, 0, 260, 48, 3)
        body += rect(17, 10, 55, 21, "#e8e2d5", 1)
        body += rect(80, 10, 40, 21, p[2], 1)
        body += ellipse(224, 24, 14, 14, "#eee8d7")
    mx = 25 if kind in (3, 5, 9) else 17
    my = 47 if kind in (0, 6, 7, 9) else 35
    mw = 260 - mx * 2
    body += rect(mx, my, mw, 284 if kind != 4 else 270, "url(#pillow)", 17)
    if textile % 3 == 0:
        body += pillow(mx + 8, my + 8, mw - 16, 59, -1)
    else:
        body += pillow(mx + 5, my + 9, mw / 2 - 9, 58, -2)
        body += pillow(mx + mw / 2 + 3, my + 7, mw / 2 - 9, 58, 2)
    end = 307 if kind in (4, 5) else 326
    body += path(
        f"M{mx} {my + 76}Q130 {my + 65} {260 - mx} {my + 78}"
        f"L{260 - mx} {end}Q130 {end + 11} {mx} {end - 2}Z",
        "url(#cloth)",
    )
    body += rect(mx + 1, my + 82, mw - 2, end - my - 85, "url(#weave)", 8)
    body += path(
        f"M{mx} {my + 75}Q130 {my + 90} {260 - mx} {my + 77}"
        f"L{260 - mx} {my + 100}Q130 {my + 112} {mx} {my + 101}Z",
        p[3],
    )
    for x in (mx + 14, mx + 53, 260 - mx - 23):
        body += path(
            f"M{x} {my + 111}Q{x - 9} {my + 160} {x + 5} {end - 14}",
            "none",
            'stroke="#fff" stroke-width="2" stroke-opacity=".15"',
        )
    if textile % 5 == 0:
        for y in range(my + 126, end, 24):
            body += line(mx + 6, y, 254 - mx, y + 3, p[4], 1.4, 'stroke-opacity=".45"')
    elif textile % 5 == 1:
        body += rect(mx - 2, end - 54, mw + 4, 38, p[4], 1)
        for x in range(mx, 261 - mx, 7):
            body += line(x, end - 16, x - 1, end - 9, p[4], 1)
        body += line(mx, end - 36, 260 - mx, end - 36, p[0], 2)
    elif textile % 5 == 2:
        for x in range(mx + 15, 250 - mx, 26):
            body += line(x, my + 110, x, end - 8, p[4], 1, 'stroke-opacity=".3"')
        for y in range(my + 120, end, 27):
            body += line(mx + 3, y, 257 - mx, y, p[4], 1, 'stroke-opacity=".3"')
    elif textile % 5 == 3:
        body += path(
            f"M{mx + 5} {end - 90}L{mx + 90} {end - 83}L{mx + 85} {end + 2}L{mx - 2} {end - 4}Z",
            p[4],
        )
        body += path(
            f"M{mx + 18} {end - 85}L{mx + 15} {end - 1}M{mx + 40} {end - 83}L{mx + 39} {end + 1}",
            "none",
            f'stroke="{p[3]}" stroke-width="2"',
        )
    return group(body, 'filter="url(#shadow)"')


def desk(kind: int, p: tuple[str, ...]) -> str:
    shapes = [
        "M17 28C51-4 86 23 122 22C175 24 198-6 260 15C302 29 309 99 277 129"
        "C245 159 210 128 163 134C107 140 86 160 42 143C7 131-7 65 17 28Z",
        "M10 8H222A70 70 0 0 1 222 148H10Q3 148 3 141V15Q3 8 10 8Z",
        "M8 8H292V148H209Q193 148 192 127V109Q192 98 180 98H126"
        "Q112 98 112 112V135Q112 148 97 148H8Z",
        "M2 14H298V140H2Z",
        "M28 6H272L299 32V124L275 149H25L1 124V32Z",
        "M8 5H292V150H8Z",
        "M5 7H190Q198 7 198 16V142Q198 150 190 150H5ZM205 25H295V132H205Z",
        "M70 18H230A62 62 0 0 1 230 142H70A62 62 0 0 1 70 18Z",
        "M7 8H295V87H237V149H7Z",
        "M8 18Q70-1 135 14T292 13L297 137Q238 152 183 138T8 143Z",
        "M8 8H292V148H8Z",
    ]
    body = ""
    for x in (21, 267):
        body += rect(x, 4, 12, 150, "url(#metal)" if kind % 2 else p[0], 3)
    if kind == 3:
        for x in (37, 245):
            body += path(f"M{x} 0L{x - 18} 155H{x - 8}L{x + 10} 0Z", p[0])
    body += path(shapes[kind], "url(#wood)", 'stroke="#8b775b" stroke-width="1.3"')
    body += path(shapes[kind], "url(#grain)")
    if kind == 5:
        body += wood_rect(10, 6, 280, 27, 1)
        for x in (75, 145, 215):
            body += line(x, 8, x, 32, p[0], 3)
        body += rect(24, 12, 41, 12, "#e7e1d3", 1)
    body += group(
        rect(113, 42, 113, 70, "#a9aaa0", 4)
        + rect(118, 47, 103, 45, "#25373c", 2)
        + path("M118 47H221L118 81Z", "#4e6267")
        + rect(121, 97, 98, 11, "#5c6664", 1)
        + rect(156, 109, 25, 4, "#7d8580", 1),
        'filter="url(#small)"',
    )
    for y in (99, 104):
        for x in range(124, 219, 8):
            body += rect(x, y, 5, 2, "#aeb4ac", 0.3)
    body += group(
        rect(38, 50, 47, 63, p[4], 2)
        + line(45, 62, 76, 62, p[3], 1.3)
        + line(45, 68, 70, 68, p[3], 1.3)
        + line(45, 74, 73, 74, p[3], 1.3),
        'transform="rotate(-8 60 80)" filter="url(#small)"',
    )
    body += ellipse(263, 57, 14, 14, "#d1c7b1", 'filter="url(#small)"')
    body += ellipse(263, 57, 10, 10, "#f3eee1")
    body += ellipse(263, 57, 7, 7, "#695044")
    return group(body, 'filter="url(#shadow)"')


def storage(kind: int, dresser: bool, p: tuple[str, ...]) -> str:
    w, h = (190, 100) if dresser else (260, 110)
    body = wood_rect(0, 0, w, h, 11 if kind == 3 else 3)
    count = 2 if dresser else 3
    step = (w - 12) / count
    for i in range(count):
        x = 6 + i * step
        if kind == 0:
            body += wood_rect(x, 5, step - 3, h - 10, 2)
            for dx in range(8, int(step - 5), 8):
                body += line(x + dx, 9, x + dx, h - 9, p[0], 1.7)
        elif kind == 1:
            body += rect(x, 5, step - 3, h - 10, p[4], 2, f'stroke="{p[0]}" stroke-width="2"')
            body += wood_rect(x + 5, 12, step - 13, h - 26, 1)
        elif kind == 2:
            body += rect(
                x, 6, step - 3, h - 12, "url(#cane)", 2, f'stroke="{p[0]}" stroke-width="4"'
            )
        elif kind == 3:
            body += rect(x, 6, step - 3, h - 12, p[4], 9)
        elif kind == 4:
            body += wood_rect(x, 4 + i * 2, step + 1, h - 10, 1)
            body += line(x + 4, 8, x + 4, h - 10, "#776b59", 2)
        elif kind == 5:
            body += rect(x, 7, step - 3, h - 14, "#6d6050", 1)
            for j in range(4):
                body += rect(x + 5, 12 + j * 19, step - 13, 15, p[4] if j % 2 else p[3], 4)
        elif kind == 6:
            body += wood_rect(x, 6, step - 3, h - 12, 2)
            body += rect(x + 7, 14, step - 17, h - 30, p[3], 1)
        elif kind == 7:
            body += wood_rect(x, 5, step - 3, h - 10, 1)
            for j in range(1, 3):
                yy = 7 + j * (h - 14) / 3
                body += line(x + 2, yy, x + step - 5, yy, "#7b6954", 1.5)
                body += rect(x + step / 2 - 10, yy - 8, 20, 3, "#635d53", 1)
        elif kind == 8:
            body += rect(x, 5, step - 3, h - 10, "#d8ded9", 1, 'stroke="#858f88" stroke-width="1"')
            body += path(f"M{x + 2} 7H{x + step - 5}L{x + 2} {h - 12}Z", "#e5e9e3")
        else:
            body += rect(x, 5, step - 3, h - 10, p[2], 2)
            for yy in range(10, h - 6, 8):
                body += line(x + 4, yy, x + step - 7, yy, p[3], 2)
        if kind not in (5, 7):
            if kind in (2, 3, 8):
                body += ellipse(x + step / 2, h - 18, 3, 3, "#756852")
            else:
                body += rect(x + step / 2 - 14, h - 19, 28, 4, "#6c6050", 2)
    if kind in (2, 6, 9):
        body += rect(7, h - 2, 8, 8, p[0], 1)
        body += rect(w - 15, h - 2, 8, 8, p[0], 1)
    return group(body, 'filter="url(#shadow)"')


def shelf(kind: int, p: tuple[str, ...]) -> str:
    body = wood_rect(0, 0, 80, 225, 3)
    if kind == 1:
        body = rect(0, 0, 5, 225, "url(#metal)", 1)
        body += rect(75, 0, 5, 225, "url(#metal)", 1)
    rows = (4, 5, 3, 4, 5, 3)[kind]
    for row in range(rows):
        y = 6 + row * 213 / rows
        hh = 213 / rows - 8
        body += rect(7, y, 66, hh, "#8a795f", 1)
        if kind == 2 and row == 2:
            body += rect(9, y + 2, 62, hh - 4, "url(#cane)", 1)
            body += ellipse(40, y + 12, 3, 3, "#725d42")
        elif kind == 4 and row % 2:
            body += rect(12, y + 7, 55, hh - 12, p[4], 4)
            body += rect(30, y + 10, 18, 3, p[0], 1)
        else:
            for book in range(5):
                bw = 6 + (book * 3 + kind) % 5
                bx = 11 + book * 12
                body += rect(
                    bx,
                    y + 5 + book % 3,
                    bw,
                    hh - 10 - book % 3,
                    (p[4], p[2], p[0], p[3], "#b6ad93")[book],
                    0.6,
                )
                body += line(bx + 1, y + 9, bx + bw - 1, y + 9, "#eee5cc", 0.7)
        body += wood_rect(4, y + hh, 72, 6, 1)
    if kind == 3:
        body += rect(38, 4, 4, 217, p[0], 1)
    if kind == 5:
        body += line(4, 4, 4, 220, "#313e3c", 3)
        body += line(76, 4, 76, 220, "#313e3c", 3)
    return group(body, 'filter="url(#shadow)"')


def seat(kind: int, arm: bool, p: tuple[str, ...]) -> str:
    body = ""
    if kind == 0:
        body += rect(16, 8, 118, 136, "url(#cloth)", 30)
        body += rect(24, 55, 102, 78, "url(#cloth)", 17)
        body += rect(20, 8, 110, 48, "url(#cloth)", 24)
    elif kind == 1:
        body += wood_rect(8, 12, 134, 132, 16)
        body += rect(22, 22, 106, 113, "url(#cane)", 13)
        body += rect(24, 55, 102, 73, "url(#cloth)", 13)
        body += wood_rect(12, 9, 126, 28, 10)
    elif kind == 2:
        body += rect(8, 20, 8, 128, "url(#metal)", 4)
        body += rect(134, 20, 8, 128, "url(#metal)", 4)
        body += rect(20, 10, 110, 38, "url(#cloth)", 7)
        body += rect(20, 54, 110, 78, "url(#cloth)", 8)
    elif kind == 3:
        body += ellipse(75, 80, 70, 69, "url(#cloth)")
        body += path("M18 88Q-2 2 76 5Q154 7 132 91L118 85Q122 28 75 29Q28 29 32 86Z", p[2])
        body += ellipse(75, 92, 48, 43, "url(#cloth)")
    elif kind == 4:
        body += wood_rect(7, 5, 136, 140, 5)
        body += rect(25, 12, 100, 39, "url(#cloth)", 8)
        body += rect(25, 56, 100, 79, "url(#cloth)", 7)
        for x in (13, 133):
            body += rect(x, 18, 5, 112, p[0], 2)
    elif kind == 5:
        body += path("M25 18Q75-7 125 18L140 107Q139 146 75 148Q11 146 10 108Z", "url(#wood)")
        body += path("M33 28Q75 8 117 28L127 109Q121 134 75 136Q27 134 23 108Z", "url(#cloth)")
        body += path("M33 62Q75 51 117 62", "none", f'stroke="{p[3]}" stroke-width="3"')
    elif kind == 6:
        body += rect(5, 3, 140, 145, "url(#cloth)", 13)
        body += rect(23, 53, 104, 79, "url(#cloth)", 7, 'stroke="#fff" stroke-opacity=".15"')
        body += rect(19, 8, 112, 42, "url(#cloth)", 12)
        for x in (49, 100):
            for y in (71, 109):
                body += ellipse(x, y, 2, 2, p[2])
                body += line(x - 5, y - 5, x + 5, y + 5, p[3], 0.8)
    else:
        body += rect(10, 10, 130, 132, "url(#cane)", 25, f'stroke="{p[0]}" stroke-width="8"')
        body += ellipse(75, 93, 49, 43, "url(#pillow)")
        for y in (20, 26, 32):
            body += path(
                f"M23 {y + 18}Q75 {y - 13} 127 {y + 18}",
                "none",
                f'stroke="{p[0]}" stroke-width="3"',
            )
    if arm and kind in (0, 2, 4, 6):
        body += rect(3, 45, 20, 91, "url(#wood)" if kind == 4 else "url(#cloth)", 9)
        body += rect(127, 45, 20, 91, "url(#wood)" if kind == 4 else "url(#cloth)", 9)
    if arm:
        body += pillow(47, 63, 53, 54, -13 + kind * 3)
    else:
        body += path("M32 126Q75 139 118 126", "none", f'stroke="{p[3]}" stroke-opacity=".65"')
    return group(body, 'filter="url(#shadow)"')


def nightstand(kind: int, p: tuple[str, ...]) -> str:
    if kind % 5 == 0:
        body = ellipse(43, 43, 41, 41, "url(#wood)", 'stroke="#aa9272"')
    elif kind % 5 == 1:
        body = wood_rect(0, 0, 86, 86, 3)
        body += wood_rect(4, 64, 78, 20, 1)
        body += rect(32, 71, 22, 3, "#635a4c", 1)
    elif kind % 5 == 2:
        body = rect(2, 2, 82, 82, p[4], 17, f'stroke="{p[0]}" stroke-width="3"')
    elif kind % 5 == 3:
        body = path("M12 0H74L86 12V74L74 86H12L0 74V12Z", "url(#wood)")
    else:
        body = wood_rect(0, 0, 86, 86, 2)
        body += rect(5, 60, 76, 21, "url(#cane)", 1)
    body += rect(9, 38, 22, 32, p[2], 1, 'transform="rotate(-6 20 53)"')
    body += line(12, 43, 26, 43, p[4], 1)
    body += ellipse(55, 33, 23, 23, "#d4c8ad", 'filter="url(#small)"')
    body += ellipse(55, 33, 19, 19, "#f0e9d8")
    body += ellipse(55, 33, 6, 6, "#b7a580")
    return group(body, 'filter="url(#shadow)"')


def plant(kind: int, p: tuple[str, ...]) -> str:
    body = ellipse(55, 59, 29, 29, p[0], 'filter="url(#shadow)"')
    body += ellipse(55, 59, 24, 24, "#655e43")
    count = (10, 7, 15, 9, 6)[kind]
    for i in range(count):
        angle = i * 360 / count + kind * 13
        length = 28 + (i * 13) % 22
        width = (10, 19, 7, 14, 21)[kind]
        leaf = path(
            f"M55 59Q{55 - width} {59 - length + 5} 55 {59 - length}"
            f"Q{55 + width} {59 - length + 5} 55 59Z",
            ("#63744d", "#829364", "#4f6946", "#72844f")[i % 4],
        )
        leaf += line(55, 58, 55, 63 - length, "#a5af78", 0.7)
        body += group(leaf, f'transform="rotate({angle} 55 59)"')
    return body


def parts(index: int, p: tuple[str, ...]) -> dict[str, str]:
    block, offset = divmod(index, 10)
    return {
        "Bett": bed(offset, index, p),
        "Schreibtisch": desk(10 if index + 151 in (160, 167) else (offset * 3 + block * 2) % 10, p),
        "Schrank": storage((offset + block * 3) % 10, False, p),
        "Kommode": storage((offset * 3 + block + 2) % 10, True, p),
        "Regal": shelf((offset + block * 2) % 6, p),
        "Stuhl": seat((offset * 3 + block) % 8, False, p),
        "Sessel": seat((offset + block * 3 + 1) % 8, True, p),
        "Nachttisch": nightstand(offset + block, p),
        "Pflanze": plant((offset + block * 2) % 5, p),
    }


def placed(body: str, x: float, y: float, sx: float = 1, sy: float | None = None) -> str:
    return group(body, f'transform="translate({x} {y}) scale({sx} {sx if sy is None else sy})"')


def floor(index: int, p: tuple[str, ...]) -> str:
    body = rect(65, 65, 870, 710, p[5])
    style = index // 10
    if style == 0:
        for y in range(67, 774, 21):
            body += line(66, y, 934, y, p[0], 0.7, 'stroke-opacity=".3"')
            for x in range(66 + (y % 4) * 55, 934, 175):
                body += line(x, y, x, y + 20, p[0], 0.6, 'stroke-opacity=".25"')
    elif style == 1:
        for x in range(67, 934, 29):
            body += line(x, 66, x, 774, p[0], 1, 'stroke-opacity=".3"')
            for y in range(67 + x % 4 * 60, 774, 180):
                body += line(x, y, x + 28, y, p[0], 0.6, 'stroke-opacity=".3"')
    elif style == 2:
        for y in range(68, 755, 34):
            for x in range(70, 914, 68):
                body += path(
                    f"M{x} {y}l32 32 32-32M{x + 32} {y + 32}v2",
                    "none",
                    f'stroke="{p[0]}" stroke-width="1" stroke-opacity=".3"',
                )
    elif style == 3:
        for y in range(70, 770, 50):
            body += line(67, y, 933, y, "#f0e9dd", 1.5)
            for x in range(70 + y % 100, 930, 100):
                body += line(x, y, x, min(y + 50, 773), "#f0e9dd", 1.5)
    else:
        for y in range(70, 773, 10):
            body += line(67, y, 933, y, p[4], 0.7, 'stroke-opacity=".5"')
        for x in range(70, 934, 10):
            body += line(x, 67, x, 773, p[0], 0.5, 'stroke-opacity=".12"')
    return body


def rug(index: int, p: tuple[str, ...]) -> str:
    kind = index % 5
    body = ""
    if kind == 0:
        body += ellipse(490, 419, 155, 151, p[4])
        for r in range(12, 148, 6):
            body += ellipse(
                490,
                419,
                r,
                r * 0.98,
                "none",
                f'stroke="{p[0]}" stroke-width=".6" stroke-opacity=".3"',
            )
    elif kind == 1:
        body += rect(349, 298, 287, 274, p[4], 4)
        body += rect(361, 310, 263, 250, "none", 2, f'stroke="{p[3]}" stroke-width="3"')
        for x in range(350, 637, 7):
            body += line(x, 294, x, 298, p[4], 2)
            body += line(x, 572, x, 577, p[4], 2)
    elif kind == 2:
        body += rect(350, 295, 285, 284, p[3], 5)
        for y in range(305, 573, 20):
            body += line(355, y, 630, y, p[4], 6, 'stroke-opacity=".65"')
    elif kind == 3:
        body += path(
            "M359 348Q362 288 428 299L570 305Q649 309 636 384"
            "L619 515Q612 581 549 570L403 564Q334 555 345 490Z",
            p[4],
        )
        body += path(
            "M378 355Q443 334 478 385T604 428M370 465Q444 432 493 485T605 510",
            "none",
            f'stroke="{p[3]}" stroke-width="7" stroke-opacity=".5"',
        )
    else:
        body += rect(350, 300, 284, 270, p[4], 20)
        for x in range(365, 625, 28):
            for y in range(315, 560, 28):
                body += path(f"M{x} {y + 7}l7-7 7 7-7 7Z", p[3], 'opacity=".35"')
    return body


def room(index: int, p: tuple[str, ...], assets: dict[str, str]) -> str:
    body = floor(index, p) + rug(index, p)
    body += placed(assets["Bett"], 105, 105)
    body += placed(assets["Schreibtisch"], 525, 104)
    body += placed(assets["Nachttisch"], 385, 112, 0.85)
    body += placed(assets["Stuhl"], 611, 282, 0.73)
    body += placed(assets["Sessel"], 655, 445, 1.06)
    body += placed(assets["Regal"], 831, 302, 0.86)
    body += placed(assets["Schrank"], 105, 631, 0.98)
    body += placed(assets["Kommode"], 385, 648, 0.91)
    body += placed(assets["Pflanze"], 117, 484)
    body += path(
        "M620 775V680M620 680A95 95 0 0 1 715 775",
        "none",
        'stroke="#a89b84" stroke-width="1.3" stroke-dasharray="5 5"',
    )
    body += path("M620 775V680", "none", 'stroke="#8d7c65" stroke-width="5"')
    body += path(
        "M620 775H65V65H935V775H715",
        "none",
        'stroke="#4e514a" stroke-width="16" stroke-linejoin="round"',
    )
    body += path("M618 765H75V75H925V765H717", "none", 'stroke="#f7f3e8" stroke-width="4"')
    body += rect(479, 57, 345, 15, "#c4d6d5", 1, 'stroke="#7f9694" stroke-width="3"')
    body += line(650, 59, 650, 70, "#f3f6eb", 3)
    body += rect(515, 83, 265, 13, "#e9e9df", 2, 'stroke="#b9bbaf" stroke-width="1"')
    for x in range(522, 777, 7):
        body += line(x, 86, x, 94, "#c4c6b8", 3)
    orientation = index % 4
    if orientation == 1:
        body = group(body, 'transform="translate(1000 0) scale(-1 1)"')
    elif orientation == 2:
        body = group(body, 'transform="translate(1000 840) rotate(180)"')
    elif orientation == 3:
        body = group(body, 'transform="translate(0 840) scale(1 -1)"')
    return svg(body, p, 1000, 840, NAMES[index])


def svg(body: str, p: tuple[str, ...], width: int, height: int, title: str) -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" role="img"><title>{escape(title)}</title>'
        + defs(p)
        + rect(0, 0, width, height, "#faf9f6")
        + body
        + "</svg>"
    )


def furniture(index: int, p: tuple[str, ...], assets: dict[str, str]) -> str:
    placements = {
        "Bett": (58, 36, 1.0, 410),
        "Schreibtisch": (414, 80, 1.0, 255),
        "Schrank": (837, 94, 1.0, 255),
        "Kommode": (66, 492, 1.2, 640),
        "Regal": (423, 358, 1.0, 620),
        "Stuhl": (614, 421, 0.87, 595),
        "Sessel": (881, 395, 1.15, 610),
        "Nachttisch": (142, 738, 0.95, 855),
        "Pflanze": (438, 732, 1.0, 870),
    }
    body = ""
    for label, (x, y, scale, baseline) in placements.items():
        body += placed(assets[label], x, y, scale)
        body += (
            f'<text x="{x}" y="{baseline}" font-family="Arial,sans-serif" '
            f'font-size="16" fill="#575a54">{label}</text>'
        )
    body += (
        f'<text x="704" y="790" font-family="Georgia,serif" font-size="28" '
        f'fill="#353a35">{NAMES[index]}</text>'
    )
    body += (
        '<text x="704" y="821" font-family="Arial,sans-serif" font-size="15" '
        'fill="#767b73">Material- und Konstruktionsstudie</text>'
    )
    return svg(body, p, 1200, 920, NAMES[index] + " – Möbelübersicht")


def generate(output: Path) -> None:
    output.mkdir(parents=True, exist_ok=True)
    manifest = []
    for index in range(50):
        identifier = str(index + 151)
        destination = output / identifier
        destination.mkdir(exist_ok=True)
        palette = PALETTES[(index * 3 + index // 10) % 10]
        assets = parts(index, palette)
        for name, content in (
            ("room", room(index, palette, assets)),
            ("furniture", furniture(index, palette, assets)),
        ):
            root = ElementTree.fromstring(content)
            ids = [node.attrib["id"] for node in root.iter() if "id" in node.attrib]
            if len(ids) != len(set(ids)):
                raise ValueError(f"Duplicate IDs in {identifier}/{name}")
            (destination / f"{name}.svg").write_text(content, encoding="utf-8")
        desk_kind = (index % 10 * 3 + index // 10 * 2) % 10
        desk_description = (
            "schlichter rechteckiger Tisch" if index + 151 in (160, 167) else DESK_NAMES[desk_kind]
        )
        manifest.append(
            {
                "id": identifier,
                "name": NAMES[index],
                "description": f"{BED_NAMES[index % 10]}; {desk_description}; "
                "eigene Kombination aus Stauraum, Sitzmöbeln und textilen Details.",
                "room": f"{identifier}/room.svg",
                "furniture": f"{identifier}/furniture.svg",
            }
        )
    (output / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"Generated {len(manifest)} designs; all 100 SVGs pass XML and unique-ID validation.")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path(__file__).parent)
    args = parser.parse_args()
    generate(args.output)


if __name__ == "__main__":
    main()
