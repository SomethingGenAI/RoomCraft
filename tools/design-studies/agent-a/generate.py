"""Fifty independently specified domestic furniture studies; Python standard library only."""

from __future__ import annotations

import argparse
import json
import random
from html import escape
from pathlib import Path
from xml.etree import ElementTree

# Name, desk construction, bed construction, cabinet construction, seat construction.
REGULAR_DESK_IDS = {8, 12, 15, 18, 19, 20, 29, 42, 43}
DESIGNS = [
    ("Birke am Fenster", 0, 0, 0, 0),
    ("Weiche Ecke", 1, 1, 1, 1),
    ("Werkstatt zuhause", 2, 2, 2, 2),
    ("Wiener Geflecht", 3, 3, 3, 3),
    ("Polster und Eiche", 4, 4, 4, 4),
    ("Kleine Schreibstube", 5, 5, 5, 5),
    ("Runde Kanten", 6, 6, 6, 6),
    ("Fensternische", 7, 7, 7, 7),
    ("Stahl und Leinen", 8, 8, 8, 8),
    ("Schmale Dielen", 9, 9, 9, 9),
    ("Nierenform", 10, 4, 2, 6),
    ("Schwalbenschwanz", 11, 0, 5, 3),
    ("Abgerundetes L", 12, 6, 8, 1),
    ("Bogen am Arbeitsplatz", 13, 1, 3, 7),
    ("Schreibtisch mit Fluegel", 14, 8, 6, 0),
    ("Atelier im Alltag", 15, 2, 9, 4),
    ("Kork und Buche", 16, 5, 0, 8),
    ("Geteilte Platte", 17, 7, 4, 2),
    ("Schlanker Sekretaer", 18, 3, 7, 5),
    ("Kleiner Erker", 19, 9, 1, 9),
    ("Pillenform", 20, 6, 5, 0),
    ("Freie Vorderkante", 21, 4, 8, 3),
    ("Schiebetuerzimmer", 22, 8, 1, 6),
    ("Bank am Bett", 23, 0, 4, 9),
    ("Lamellen und Rundrohr", 24, 3, 7, 2),
    ("Gedrehter Arbeitsplatz", 25, 7, 0, 5),
    ("Ablage am Rand", 26, 1, 3, 8),
    ("Esche mit Struktur", 27, 5, 6, 1),
    ("Kompakter Winkel", 28, 9, 9, 4),
    ("Weicher Halbkreis", 29, 2, 2, 7),
    ("Klammergestell", 30, 8, 7, 3),
    ("Papier und Holz", 31, 5, 1, 6),
    ("Zwei Ebenen", 32, 7, 5, 9),
    ("Sperrholzkante", 33, 2, 9, 2),
    ("Kleiner Freischwinger", 34, 9, 3, 5),
    ("Insel am Fenster", 35, 1, 6, 8),
    ("Lesenische", 36, 4, 0, 1),
    ("Faltkante", 37, 6, 4, 4),
    ("Alte Kommode neu", 38, 0, 8, 7),
    ("Schlichte Kassette", 39, 3, 2, 0),
    ("Sanfte Welle", 40, 5, 9, 4),
    ("Raum fuer zwei Pflanzen", 41, 9, 6, 7),
    ("Kleine Schreibinsel", 42, 3, 3, 0),
    ("Seitenfluegel", 43, 7, 0, 3),
    ("Abgerundetes Trapez", 44, 2, 7, 6),
    ("Einfacher Alltag", 45, 6, 4, 9),
    ("Offene Holzrahmen", 46, 0, 1, 2),
    ("Kompakter Bogen", 47, 4, 8, 5),
    ("Kanalpolster", 48, 1, 5, 8),
    ("Ecke mit Charakter", 49, 8, 2, 1),
]

PALETTES = [
    ("#c6a579", "#e4cda9", "#6e7c68", "#9ba58d", "#e8e2d6"),
    ("#a97e56", "#d2b28a", "#738393", "#a4b4bf", "#e2dfd8"),
    ("#b5a184", "#d6c6aa", "#b59d7c", "#d0bea5", "#e6e5df"),
    ("#79543c", "#ac8460", "#8e745b", "#bba58c", "#e5e0d5"),
    ("#c4b197", "#e2d3bb", "#687c79", "#a0b0a7", "#e9e7df"),
    ("#b68c64", "#d9b78c", "#9a7771", "#c3a49b", "#ece5dc"),
    ("#a6a393", "#d0ccba", "#7d7f91", "#aaaab8", "#e9e7e2"),
    ("#c7ab82", "#e6d3ad", "#a5a18a", "#c5c0a9", "#efebe1"),
    ("#987b60", "#bca18a", "#5b6b78", "#919faa", "#e2e1db"),
    ("#c2a983", "#dfccab", "#8b8b65", "#b4b28f", "#e9e4d7"),
]

DESK_DESCRIPTIONS = [
    "Gerader Holztisch mit sanft gerundeten Ecken",
    "Breit gerundete Tischplatte",
    "Schraeg geschnittene Werkbank mit Metallkanten",
    "Achteckige Tischplatte",
    "Ovaler Arbeitsplatz",
    "Sekretaer mit hinterer Ablage",
    "Organische Vorderkante mit flacher Mulde",
    "Rechtwinkliger Tisch mit Seitenfluegel",
    "Gerade Platte zwischen Metallwangen",
    "Schmaler Tisch mit Frontschublade",
    "Freie Nierenform als Schreibtisch",
    "Nach innen gezogene Vorderkante",
    "Gerundeter L-Schreibtisch",
    "Tisch mit bogenfoermiger Sitzmulde",
    "Asymmetrischer Tisch mit seitlicher Ablage",
    "Trapezplatte auf Metallrahmen",
    "Abgeschraegte Tischseite mit weicher Schreibauflage",
    "Zweiteilige Tischplatte mit Mittelfuge",
    "Kompakter Sekretaer mit Ablageriegel",
    "Fuenfeckige Platte mit flachem Erker",
    "Lange Kapselkontur",
    "Freie wellenfoermige Vorderkante",
    "Versetzte Tischkante mit kurzer Zunge",
    "Gerader flacher Tisch mit Schublade",
    "Schmal zulaufende Platte mit Metallkanten",
    "Schraeg gestelltes Parallelogramm",
    "Tisch mit schmalem Seitenfach",
    "Beidseitig sanft gewoelbte Tischplatte",
    "Kompakter L-Winkel",
    "Halbkreisfoermiger Arbeitsplatz",
    "Gerade Tischplatte mit seitlichen Metallklammern",
    "Einseitig gefaste Platte mit Schublade",
    "Schreibtisch mit erhoehter hinterer Ablage",
    "Facettierte Platte mit Metallkanten",
    "Gerade linke Kante und runder rechter Abschluss",
    "Bauchige Linse als Tischplatte",
    "Tisch mit kleiner V-foermiger Sitzmulde",
    "Nach vorn verjuengte Platte",
    "Gerader Schreibtisch mit breiter Schublade",
    "Gefaste Ecken mit hinterem Ablageriegel",
    "Wellenkontur mit eingelassener Schreibauflage",
    "Tisch mit mittiger vorspringender Zunge",
    "Kompakte Kapselplatte",
    "Tisch mit zwei kurzen Seitenfluegeln",
    "Weich gerundetes Trapez",
    "Schlichte duenne Platte mit Schublade",
    "Holzplatte zwischen schlanken Metallkanten",
    "Tiefe Bogenmulde am Arbeitsplatz",
    "Gerade Platte mit breitem Ablageriegel",
    "Langer Seitenfluegel mit hinterer Ablage",
]

DESK_PATHS = [
    "M8 5H172Q180 5 180 13V78Q180 86 172 86H8Q0 86 0 78V13Q0 5 8 5Z",
    "M22 4H158Q180 4 180 26V64Q180 86 158 86H22Q0 86 0 64V26Q0 4 22 4Z",
    "M0 10L174 0L180 78L8 90Z",
    "M12 5H168L180 17V73L168 85H12L0 73V17Z",
    "M40 1H140C193 1 193 87 140 87H40C-13 87-13 1 40 1Z",
    "M0 0H180V69H130V83H0Z",
    "M17 0H164Q180 0 180 16V80Q135 96 91 81Q48 69 0 83V17Q0 0 17 0Z",
    "M0 0H180V91H128V62H0Z",
    "M0 0H180V82H0Z",
    "M6 4H174V79H6Z",
    "M15 12C50-8 73 17 98 7C155-15 194 23 177 64C165 97 128 81 99 72"
    "C65 65 38 102 11 76C-5 60-7 30 15 12Z",
    "M0 0H180L164 85L91 75L16 85Z",
    "M12 0H168Q180 0 180 12V98Q180 110 166 110H132V69H12Q0 69 0 57V12Q0 0 12 0Z",
    "M0 5H180V80H124Q90 50 56 80H0Z",
    "M0 10H126V0H180V92H136V76H0Z",
    "M18 0H162L180 90H0Z",
    "M0 0H145L180 34V85H0Z",
    "M0 3H85V83H0ZM94 0H180V86H94Z",
    "M0 0H180V69L172 78H8L0 69Z",
    "M0 10L90 0L180 10V84H0Z",
    "M35 0H145A40 40 0 0 1 145 80H35A40 40 0 0 1 35 0Z",
    "M4 0H176Q180 0 180 8V82Q135 61 95 83Q52 99 0 82V8Q0 0 4 0Z",
    "M0 0H180V73H103V84H0Z",
    "M0 0H180V70H0Z",
    "M9 0H171L180 75H0Z",
    "M0 30L155 0L180 70L25 100Z",
    "M0 0H180V90H147V72H0Z",
    "M0 8Q90-8 180 8V80Q90 95 0 80Z",
    "M0 0H180V105H139V65H0Z",
    "M0 0H180V15C180 108 0 108 0 15Z",
    "M0 8H180V82H0Z",
    "M0 0H170L180 12V82H0Z",
    "M0 0H180V85H0Z",
    "M12 0H168L180 12V76L168 88H12L0 76V12Z",
    "M0 0H150Q180 0 180 30V56Q180 86 150 86H0Z",
    "M25 0Q-5 40 25 80H155Q185 40 155 0Z",
    "M0 0H180V80H115L90 62L65 80H0Z",
    "M0 5H180L165 85H15Z",
    "M0 0H180V80H0Z",
    "M8 0H172L180 8V72L172 80H8L0 72V8Z",
    "M0 12C45-11 60 20 95 8C130-7 155-2 180 12V77C145 94 124 69 90 81C52 96 25 89 0 77Z",
    "M0 0H180V74H132V91H48V74H0Z",
    "M38 0H142Q180 0 180 40Q180 80 142 80H38Q0 80 0 40Q0 0 38 0Z",
    "M0 0H180V88H130V65H50V88H0Z",
    "M27 0H153Q161 0 164 8L180 77Q181 86 171 86H9Q-1 86 0 77L16 8Q19 0 27 0Z",
    "M0 0H180V77H0Z",
    "M0 0H180V83H0Z",
    "M0 0H180V88H131Q90 43 49 88H0Z",
    "M0 0H180V82H0Z",
    "M0 0H180V113H129V75H0Z",
]


def rect(x: float, y: float, w: float, h: float, fill: str, r: float = 0, extra: str = "") -> str:
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" {extra}/>'


def path(
    d: str, fill: str = "none", stroke: str = "none", width: float = 1, extra: str = ""
) -> str:
    return f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{width}" {extra}/>'


def ellipse(x: float, y: float, rx: float, ry: float, fill: str, extra: str = "") -> str:
    return f'<ellipse cx="{x}" cy="{y}" rx="{rx}" ry="{ry}" fill="{fill}" {extra}/>'


def group(content: str, transform: str = "", extra: str = "") -> str:
    return f'<g transform="{transform}" {extra}>{content}</g>'


def definitions(p: tuple[str, ...], index: int) -> str:
    wood, light, cloth, accent, _ = p
    return f'''<defs>
    <linearGradient id="wood" x2=".95" y2=".3"><stop stop-color="{light}"/>
    <stop offset=".35" stop-color="{wood}"/><stop offset=".7" stop-color="{light}"/>
    <stop offset="1" stop-color="{wood}"/></linearGradient>
    <linearGradient id="fabric" x2=".25" y2="1"><stop stop-color="{accent}"/>
    <stop offset=".45" stop-color="{cloth}"/><stop offset=".88" stop-color="{cloth}"/>
    <stop offset="1" stop-color="{accent}"/></linearGradient>
    <radialGradient id="linen" cx=".4" cy=".35" r=".75"><stop stop-color="#faf9f2"/>
    <stop offset=".65" stop-color="#e8e4d8"/><stop offset="1" stop-color="#c6c3b9"/>
    </radialGradient>
    <filter id="shadow" x="-30%" y="-30%" width="170%" height="180%">
    <feDropShadow dx="2" dy="5" stdDeviation="3" flood-color="#25231e" flood-opacity=".25"/>
    </filter><filter id="soft"><feDropShadow dx=".6" dy="1.7" stdDeviation="1.3"
    flood-color="#322b24" flood-opacity=".24"/></filter>
    <pattern id="grain" width="31" height="135" patternUnits="userSpaceOnUse">
    <path d="M4 0Q0 35 4 70T5 140M12 0Q18 40 12 80T13 140M24 0Q19 60 24 135"
    fill="none" stroke="#493822" stroke-width=".45" opacity=".17"/></pattern>
    <pattern id="weave" width="4" height="4" patternUnits="userSpaceOnUse">
    <path d="M0 1H4M1 0V4" fill="none" stroke="#fff" stroke-width=".4" opacity=".17"/></pattern>
    <pattern id="cane" width="6" height="6" patternUnits="userSpaceOnUse">
    <rect width="6" height="6" fill="{light}"/><path d="M0 1H6M1 0V6M0 5H6M5 0V6"
    fill="none" stroke="{wood}" stroke-width=".7"/>
    <circle cx="3" cy="3" r="1" fill="#6e5940"/></pattern>
    <pattern id="floor" width="164" height="42" patternUnits="userSpaceOnUse">
    <rect width="164" height="42" fill="{p[4]}"/>
    <path d="M0 0H164M0 21H164M0 42H164M25 0V21M107 21V42"
    fill="none" stroke="#988770" stroke-width=".7" opacity=".24"/>
    <path d="M0 9Q80 5 164 11M0 31Q92 36 164 30" fill="none"
    stroke="#ad997b" stroke-width=".6" opacity=".18"/></pattern>
    <pattern id="tile" width="62" height="62" patternUnits="userSpaceOnUse">
    <rect width="62" height="62" fill="{p[4]}"/><path d="M0 0H62V62"
    fill="none" stroke="#aaa89f" stroke-width="1" opacity=".45"/></pattern>
    <pattern id="stripe" width="16" height="16" patternUnits="userSpaceOnUse">
    <rect width="16" height="16" fill="{cloth}"/><rect width="5" height="16"
    fill="{accent}" opacity=".7"/></pattern>
    </defs>'''


def timber(x: float, y: float, w: float, h: float, r: float = 2) -> str:
    return (
        rect(x, y, w, h, "url(#wood)", r)
        + rect(x, y, w, h, "url(#grain)", r)
        + rect(
            x + 1,
            y + 1,
            w - 2,
            h - 2,
            "none",
            max(0, r - 1),
            'stroke="#fff" stroke-opacity=".28" stroke-width=".8"',
        )
    )


def bed(kind: int, index: int, p: tuple[str, ...]) -> str:
    out = ""
    if kind == 0:  # Solid platform, joined head rail.
        out += timber(0, 0, 146, 218, 2) + timber(-5, 0, 156, 20, 2)
    elif kind == 1:  # Rounded fully upholstered frame, divided headboard.
        out += rect(-5, -4, 156, 225, "url(#fabric)", 19)
        out += rect(-8, -8, 162, 34, "url(#fabric)", 12)
        for x in range(5, 145, 24):
            out += path(f"M{x} -5V23", stroke=p[1], extra='opacity=".35"')
    elif kind == 2:  # Box bed with visible storage breaks.
        out += timber(-3, 0, 152, 220) + timber(0, -7, 146, 18)
        for y in (75, 145):
            out += path(f"M-3 {y}H7M139 {y}H149", stroke="#6e5842")
    elif kind == 3:
        out += timber(-4, 0, 154, 218, 8) + timber(-9, -9, 164, 35, 8)
        out += rect(0, -2, 146, 19, "url(#cane)", 4)
    elif kind == 4:
        out += rect(-4, 3, 154, 215, "url(#fabric)", 14)
        out += rect(-10, -5, 166, 29, "url(#fabric)", 8)
        for x in (20, 51, 84, 119):
            out += ellipse(x, 9, 1.8, 1.8, p[0])
    elif kind == 5:
        out += timber(-10, -5, 166, 230, 1)
        for x in range(-4, 151, 9):
            out += path(f"M{x} -3V21", stroke="#77634b", width=3)
    elif kind == 6:
        out += timber(-4, -4, 154, 225, 28)
        out += rect(1, -3, 144, 30, "url(#fabric)", 16)
    elif kind == 7:
        out += timber(-3, 0, 152, 218)
        out += timber(-12, -6, 170, 22) + timber(-12, 5, 10, 210)
        out += rect(-9, 29, 8, 155, "url(#fabric)", 4)
    elif kind == 8:
        for x in (-5, 146):
            out += rect(x, -6, 5, 225, "#52575a", 2)
        for y in (-6, 9, 216):
            out += rect(-5, y, 156, 5, "#52575a", 2)
        for x in range(8, 145, 18):
            out += rect(x, -4, 3, 28, "#777d7c", 1)
    else:
        out += timber(-4, -5, 154, 226, 4)
        out += timber(-9, -8, 164, 26, 2)
        out += rect(3, -1, 140, 11, "url(#fabric)", 4)
    out += rect(5, 20, 136, 188, "url(#linen)", 12)
    for x, angle in ((12, -3), (77, 3)):
        pillow = path(
            f"M{x} 27Q{x + 29} 21 {x + 56} 27Q{x + 61} 42 {x + 55} 61"
            f"Q{x + 27} 67 {x} 60Q{x - 5} 43 {x} 27Z",
            "url(#linen)",
            extra='filter="url(#soft)"',
        )
        pillow += path(f"M{x + 4} 29Q{x + 27} 26 {x + 51} 30", stroke="#fff", extra='opacity=".8"')
        out += group(pillow, f"rotate({angle} {x + 28} 43)")
    out += path(
        "M6 75Q42 70 72 77Q108 71 140 76L141 198Q108 212 75 205Q40 212 5 201Z", "url(#fabric)"
    )
    out += path("M6 75Q42 70 72 77Q108 71 140 76L140 95Q74 91 6 94Z", p[3])
    out += rect(9, 97, 128, 99, "url(#weave)", 6)
    for j in range(7):
        x = 14 + j * 18
        out += path(
            f"M{x} 100Q{x - 6} 133 {x + 4} 160T{x} 198",
            stroke=p[3],
            width=1.5,
            extra='opacity=".3"',
        )
    if index % 4 == 0:
        out += path("M6 162Q80 169 140 161L140 190Q78 197 6 190Z", "url(#linen)")
        for y in (171, 178, 185):
            out += path(f"M7 {y}Q80 {y + 6} 140 {y}", stroke=p[0], width=0.7)
    elif index % 4 == 1:
        for y in range(107, 200, 21):
            out += path(f"M7 {y}Q74 {y + 6} 139 {y}", stroke=p[3], width=0.7)
        for x in range(18, 140, 24):
            out += path(f"M{x} 99V200", stroke=p[3], width=0.6)
    elif index % 4 == 2:
        out += group(rect(77, 149, 59, 49, "url(#stripe)", 1), "rotate(5 105 170)")
    return group(out, extra='filter="url(#shadow)"')


def desk(kind: int, p: tuple[str, ...]) -> str:
    out = ""
    leg = "#515957" if kind % 3 == 0 else p[0]
    for x in (8, 163):
        out += rect(x, 6, 9, 83, leg, 2)
    out += path(DESK_PATHS[kind], "url(#wood)", p[0], 1.2, 'filter="url(#shadow)"')
    out += path(DESK_PATHS[kind], "url(#grain)")
    if kind in (2, 8, 15, 24, 30, 33, 37, 46):
        out += path("M4 5L4 76M175 5L175 76", stroke="#555e5d", width=3)
    if kind in (5, 7, 14, 18, 26, 32, 39, 43, 48, 49):
        out += timber(3, 2, 174, 13, 1)
        out += path("M9 16H171", stroke="#68553e", width=1.3)
    if kind in (9, 23, 31, 38, 45):
        out += path("M9 65H171", stroke="#846b4d", width=1)
        out += rect(75, 66, 30, 2, "#716352", 1)
    if kind in (16, 27, 40):
        out += rect(42, 21, 99, 49, "#a18c6a", 11, 'opacity=".38"')
    # Keyboard, screen and discreet objects are drawn at human scale.
    out += rect(60, 24, 66, 33, "#505a5e", 2, 'filter="url(#soft)"')
    out += rect(63, 26, 60, 27, "#273a44", 1)
    out += path("M63 26H123L63 47Z", "#3d515a")
    out += rect(57, 57, 72, 17, "#b0b4b2", 2)
    for row in range(3):
        for col in range(12):
            out += rect(61 + col * 5.3, 60 + row * 3.2, 3.6, 1.9, "#697370", 0.4)
    out += rect(81, 69, 24, 3, "#88928e", 0.5)
    out += group(
        rect(17, 27, 23, 34, "#f1ede2", 1, 'filter="url(#soft)"')
        + path("M21 34H35M21 40H35M21 46H31", stroke=p[2], width=0.8),
        "rotate(-7 28 44)",
    )
    out += ellipse(153, 43, 8, 8, "#f6f1e7", 'filter="url(#soft)"')
    out += ellipse(153, 43, 5, 5, "#695345")
    out += path("M159 40Q168 39 164 46H159", stroke="#ded5c7", width=2)
    return out


def cabinet(kind: int, width: int, height: int, p: tuple[str, ...], drawers: bool) -> str:
    out = ""
    if kind in (2, 5, 8):
        for x in (7, width - 12):
            out += rect(x, -3, 5, height + 8, "#5e5d55", 1)
    radius = 9 if kind in (1, 6) else 2
    out += timber(0, 0, width, height, radius)
    count = 2 + kind % 3
    unit = (width - 10) / count
    for j in range(count):
        x = 5 + j * unit
        if kind == 3:
            out += rect(x + 2, 5, unit - 4, height - 10, "url(#cane)", 1)
        elif kind == 4:
            for xx in range(round(x + 2), round(x + unit - 2), 5):
                out += path(f"M{xx} 5V{height - 5}", stroke=p[0], width=2)
        elif kind == 7:
            out += rect(x + 2, 5, unit - 4, height - 10, p[4], 1)
        elif kind == 9:
            out += rect(
                x + 4, 7, unit - 8, height - 14, "none", 1, f'stroke="{p[0]}" stroke-width="2"'
            )
        if j:
            out += path(f"M{x} 4V{height - 4}", stroke="#67553e", width=0.8)
        if kind == 1:
            out += path(f"M{x + 3} 4V{height - 5}", stroke="#e8decb", width=1.2)
        if kind == 6:
            out += ellipse(x + unit / 2, 9, 3, 2, "#655c4b")
        elif kind not in (0, 4):
            out += rect(x + unit / 2 - 8, 7, 16, 2, "#756653", 1)
        if drawers:
            out += path(f"M{x + 2} {height / 2}H{x + unit - 2}", stroke=p[0], width=0.8)
    if kind == 0:
        out += path(f"M3 {height - 6}H{width - 3}", stroke="#77664d", width=2)
    return group(out, extra='filter="url(#shadow)"')


def shelf(kind: int, p: tuple[str, ...]) -> str:
    out = timber(0, 0, 43, 147, 2)
    cells = 3 + kind % 3
    h = 139 / cells
    rng = random.Random(kind * 513)
    for j in range(cells):
        y = 4 + j * h
        out += rect(4, y, 35, h - 4, "#75624b")
        if kind in (1, 4, 7) and j % 2:
            out += rect(7, y + 4, 29, h - 11, "url(#cane)", 2)
        else:
            x = 6.0
            while x < 34:
                w = rng.randint(3, 6)
                out += rect(
                    x,
                    y + rng.randint(2, 6),
                    w,
                    h - 10,
                    rng.choice([p[2], p[3], "#e1d6bc", "#99745c", "#b6b3a5"]),
                    0.5,
                )
                x += w + 1
        out += timber(1, y + h - 4, 41, 4, 0)
    return group(out, extra='filter="url(#shadow)"')


def seat(kind: int, p: tuple[str, ...], armchair: bool = False) -> str:
    out = ""
    for x in (7, 45):
        out += rect(x, 2, 4, 53, "#5d625f" if kind % 3 == 0 else p[0], 1)
    r = [8, 20, 2, 7, 12, 2, 22, 8, 4, 15][kind]
    if kind in (2, 3, 5, 8):
        out += timber(2, 7, 52, 45, r)
        out += rect(7, 12, 42, 35, "url(#cane)" if kind == 3 else "url(#fabric)", r)
    else:
        out += rect(0, 5, 56, 49, "url(#fabric)", r)
        out += rect(
            6, 14, 44, 34, "url(#fabric)", max(2, r - 3), f'stroke="{p[3]}" stroke-width=".7"'
        )
    if kind in (0, 6, 9):
        out += path("M1 26V16Q1 1 17 1H39Q55 1 55 16V26", "none", p[2], 7)
    elif kind == 8:
        out += path("M1 44V8Q28-1 55 8V44", stroke="#525d5f", width=3)
        out += timber(4, 0, 48, 10, 4)
    else:
        out += rect(2, 1, 52, 14, "url(#wood)" if kind in (2, 3, 5) else "url(#fabric)", r)
    if armchair:
        for x in (-6, 49):
            out += rect(x, 12, 13, 42, "url(#wood)" if kind in (2, 3, 8) else "url(#fabric)", 5)
        out += group(rect(16, 21, 24, 24, "url(#linen)", 4), "rotate(-12 28 33)")
    if kind in (4, 7):
        for x in (16, 28, 40):
            out += path(f"M{x} 16V43", stroke=p[3], width=0.8)
    return group(out, extra='filter="url(#shadow)"')


def nightstand(kind: int, p: tuple[str, ...]) -> str:
    if kind in (1, 6, 9):
        out = ellipse(24, 24, 24, 24, "url(#wood)", 'filter="url(#shadow)"')
        out += ellipse(24, 24, 22, 22, "url(#grain)")
    else:
        out = group(timber(0, 0, 48, 46, 8 if kind in (4, 7) else 1), extra='filter="url(#shadow)"')
        if kind in (2, 5, 8):
            out += path("M3 42H45M7 39V46M41 39V46", stroke="#5d625e", width=2)
    out += ellipse(30, 18, 12, 12, "#d4ccb9", 'filter="url(#soft)"')
    out += ellipse(30, 18, 9, 9, "#efe7d5")
    out += ellipse(30, 18, 3, 3, "#ac9672")
    out += group(
        rect(6, 26, 15, 17, p[2], 0.5) + path("M9 30H18", stroke="#e9dfc9"), "rotate(-5 13 34)"
    )
    return out


def plant(kind: int) -> str:
    out = ellipse(37, 39, 20, 20, "#ab9176", 'filter="url(#shadow)"')
    out += ellipse(37, 38, 17, 17, "#514d38")
    rng = random.Random(kind + 80)
    count = [9, 13, 8, 16, 6, 10, 7, 18, 11, 14][kind]
    for j in range(count):
        length = rng.randint(20, 35)
        width = [9, 6, 13, 4, 14, 8, 11, 3, 8, 6][kind]
        leaf = path(
            f"M37 39C{37 - width} 28 {37 - width} {39 - length} 37 {39 - length}"
            f"C{37 + width} {39 - length + 4} {37 + width} 28 37 39Z",
            ["#486b46", "#78915a", "#5b7d4d", "#8b9b66"][j % 4],
        )
        leaf += path(f"M37 38V{42 - length}", stroke="#bccb8a", width=0.6, extra='opacity=".6"')
        out += group(leaf, f"rotate({j * 137.5} 37 38)")
    return out


def furniture_parts(index: int) -> tuple[list[str], tuple[str, ...]]:
    _, dk, bk, ck, sk = DESIGNS[index]
    p = PALETTES[(index * 7 + index // 10) % 10]
    parts = [
        bed(bk, index, p),
        desk(0 if index + 1 in REGULAR_DESK_IDS else dk, p),
        cabinet(ck, 143, 58, p, False),
        cabinet((ck + 3) % 10, 102, 47, p, True),
        shelf((ck + index // 10) % 10, p),
        seat(sk, p),
        seat((sk + index // 10) % 10, p, True),
        nightstand(bk, p),
        plant((index * 3) % 10),
    ]
    return parts, p


def svg_doc(body: str, p: tuple[str, ...], index: int, width: int, height: int) -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}"><title>{escape(DESIGNS[index][0])}</title>'
        + definitions(p, index)
        + body
        + "</svg>"
    )


def room(index: int, parts: list[str], p: tuple[str, ...]) -> str:
    # Ordinary single-room proportions, with five genuinely different furniture arrangements.
    body = rect(0, 0, 1000, 800, "#f7f7f4")
    body += rect(61, 58, 878, 685, "#535751", 5, 'filter="url(#shadow)"')
    body += rect(73, 70, 854, 661, "url(#tile)" if index % 11 == 0 else "url(#floor)")
    body += rect(78, 75, 844, 651, "none", 0, 'stroke="#fff" stroke-width="4" opacity=".6"')
    # Window and radiator sit within wall, with a genuine entry opening.
    body += rect(461, 56, 300, 15, "#b4c6c7", 1)
    body += rect(465, 59, 292, 7, "#e3f0ef")
    body += path("M611 57V70", stroke="#fff", width=3)
    body += rect(500, 79, 220, 10, "#e9e8dd", 2, 'stroke="#c7c8bb"')
    for x in range(505, 718, 7):
        body += path(f"M{x} 81V87", stroke="#babdaf", width=2)
    body += rect(576, 730, 104, 15, p[4])
    body += path(
        "M577 730V631M577 631A99 99 0 0 1 676 730", stroke="#ae9c80", extra='stroke-dasharray="5 5"'
    )
    body += path("M577 730V631", stroke="#806f56", width=3)
    # Rugs vary in construction, shape and placement, rather than only colour.
    rug = index % 5
    if rug == 0:
        body += ellipse(475, 403, 158, 163, "#dad4c4", 'filter="url(#soft)"')
        for r in range(10, 157, 5):
            body += ellipse(
                475, 403, r, r, "none", 'stroke="#aea48e" stroke-width=".6" opacity=".5"'
            )
    else:
        body += rect(315, 310, 338, 254, "#ddd7c8", 12 if rug == 1 else 1)
        for y in range(317, 561, 7):
            body += path(f"M321 {y}H647", stroke="#c5bca8", width=0.6)
        if rug in (2, 4):
            for x in range(329, 647, 27):
                body += path(f"M{x} 316V557", stroke=p[3], width=8, extra='opacity=".5"')
        body += rect(
            325, 320, 318, 234, "none", 2, f'stroke="{p[0]}" stroke-width="1.5" opacity=".5"'
        )
    layouts = [
        [
            (102, 105, 1.65),
            (604, 110, 1.55),
            (103, 617, 1.6),
            (387, 645, 1.65),
            (845, 319, 1.4),
            (715, 285, 1.35),
            (698, 476, 1.85),
            (373, 115, 1.4),
            (115, 490, 1.5),
        ],
        [
            (112, 121, 1.6),
            (573, 116, 1.75),
            (664, 640, 1.6),
            (101, 638, 1.6),
            (855, 345, 1.35),
            (690, 300, 1.35),
            (672, 469, 1.9),
            (375, 131, 1.35),
            (103, 488, 1.5),
        ],
        [
            (642, 111, 1.65),
            (117, 118, 1.75),
            (109, 631, 1.7),
            (728, 637, 1.55),
            (107, 344, 1.4),
            (243, 310, 1.35),
            (301, 480, 1.8),
            (538, 118, 1.3),
            (789, 493, 1.5),
        ],
        [
            (112, 111, 1.6),
            (600, 110, 1.65),
            (101, 637, 1.7),
            (735, 643, 1.5),
            (443, 106, 1.3),
            (730, 300, 1.3),
            (702, 473, 1.75),
            (374, 122, 1.25),
            (115, 493, 1.4),
        ],
        [
            (117, 111, 1.65),
            (594, 120, 1.65),
            (686, 640, 1.5),
            (105, 639, 1.7),
            (854, 340, 1.3),
            (706, 300, 1.3),
            (411, 482, 1.6),
            (379, 114, 1.3),
            (725, 487, 1.5),
        ],
    ]
    for item, (x, y, s) in zip(parts, layouts[index % 5], strict=True):
        body += group(item, f"translate({x} {y}) scale({s})")
    return svg_doc(body, p, index, 1000, 800)


def board(index: int, parts: list[str], p: tuple[str, ...]) -> str:
    body = rect(0, 0, 1200, 930, "#f8f8f5")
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
    placements = [
        (82, 70, 1.35),
        (414, 100, 1.6),
        (830, 120, 1.7),
        (95, 490, 1.8),
        (468, 420, 1.35),
        (877, 459, 2.0),
        (119, 746, 1.8),
        (488, 750, 1.9),
        (868, 736, 1.6),
    ]
    for j, (item, (x, y, s), label) in enumerate(zip(parts, placements, labels, strict=True)):
        body += group(item, f"translate({x} {y}) scale({s})")
        label_y = [388, 332, 332, 620, 650, 620, 891, 891, 891][j]
        body += (
            f'<text x="{[80, 414, 830, 95, 468, 877, 119, 488, 868][j]}" '
            f'y="{label_y}" font-family="Arial,sans-serif" font-size="17" '
            f'fill="#626760">{label}</text>'
        )
    return svg_doc(body, p, index, 1200, 930)


def validate(svg: str) -> None:
    root = ElementTree.fromstring(svg)
    ids = [node.attrib["id"] for node in root.iter() if "id" in node.attrib]
    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate SVG identifiers")
    for node in root.iter("{http://www.w3.org/2000/svg}path"):
        if "fill" not in node.attrib:
            raise ValueError("SVG path lacks explicit fill")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path(__file__).parent / "output")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    manifest = []
    for index, (name, dk, bk, _ck, _sk) in enumerate(DESIGNS):
        design_id = f"{index + 1:03d}"
        folder = args.output / design_id
        folder.mkdir(exist_ok=True)
        parts, palette = furniture_parts(index)
        for filename, svg in (
            ("room.svg", room(index, parts, palette)),
            ("furniture.svg", board(index, parts, palette)),
        ):
            validate(svg)
            (folder / filename).write_text(svg, encoding="utf-8")
        manifest.append(
            {
                "id": design_id,
                "name": name,
                "description": (
                    DESK_DESCRIPTIONS[0 if index + 1 in REGULAR_DESK_IDS else dk]
                    + " mit "
                    + [
                        "Massivholz-Plattformbett",
                        "gerundetem Polsterbett",
                        "Stauraumbett",
                        "Geflecht-Kopfteil",
                        "geknoepftem Polsterkopfteil",
                        "Latten-Kopfteil",
                        "rundem Holzrahmen",
                        "seitlich gerahmtem Tagesbett",
                        "Metallbett",
                        "Holzrahmen mit Polstereinlage",
                    ][bk]
                    + "."
                ),
                "room": f"{design_id}/room.svg",
                "furniture": f"{design_id}/furniture.svg",
            }
        )
    (args.output / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"Created and XML-validated {len(manifest) * 2} SVGs in {args.output}")


if __name__ == "__main__":
    main()
