"""Original product-specific vector interpretations in the Design V2 visual language."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def rect(x: float, y: float, w: float, h: float, fill: str, radius: float = 1) -> str:
    return (
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{radius}" '
        f'fill="{fill}" stroke="#968875" stroke-width=".65"/>'
    )


def drawing(key: str) -> str:
    wood, white = "#d1b58b", "#eeece5"
    if key in ("neiden", "vihals", "ellinge"):
        frame = wood if key != "vihals" else white
        result = rect(1, 1, 98, 98, frame, 2) + rect(5, 6, 90, 90, "#f5f0e7", 3)
        result += rect(1, 1, 98, 5 if key == "neiden" else 8, frame, 1)
        result += rect(14, 12, 72, 18, "#faf7f0", 5) + rect(18, 15, 64, 12, "#f4f0e7", 3)
        duvet = "#c9cbbf" if key == "neiden" else "#d3d9d9" if key == "vihals" else "#62717f"
        result += rect(6, 34, 88, 59, duvet, 3) + rect(
            6, 34, 88, 10, "#e8e4d9" if key != "ellinge" else "#c1c6c4", 2
        )
        if key == "neiden":
            result += '<path d="M3 9v82m94-82v82" stroke="#aa8c66" stroke-width="1"/>'
        if key == "ellinge":
            result += '<path d="M3 95h94M5 97h38m14 0h38" stroke="#9f825b" stroke-width=".8"/>'
        if key == "vihals":
            result += rect(1, 94, 98, 5, "#dcdcd5", 1)
        return result
    if key in ("poang", "vadehavet", "felia"):
        if key == "poang":
            return (
                (
                    '<path d="M8 16Q3 48 10 92h7Q12 48 17 16m66 0q5 32 0 76h7q7-44 2-7'
                    '6" fill="#dac79f" stroke="#a9956d" stroke-width="1"/>'
                )
                + rect(20, 6, 60, 25, "#c6bda8", 5)
                + rect(21, 33, 58, 52, "#d2c9b5", 5)
                + (
                    '<path d="M26 40h48m-48 5h48m-48 5h48m-48 5h48m-48 5h48m-48 5h48m-'
                    '48 5h48m-48 5h48" stroke="#b7ae99" stroke-width=".6"/>'
                )
            )
        if key == "vadehavet":
            return (
                rect(6, 14, 8, 77, "#b69872", 1)
                + rect(86, 14, 8, 77, "#b69872", 1)
                + rect(18, 7, 64, 23, "#c9c0a9", 4)
                + rect(18, 34, 64, 51, "#d4cbb5", 6)
                + '<path d="M23 39v40m54-40v40M15 87h70" stroke="#b5a68d" stroke-width=".9"/>'
            )
        return (
            rect(3, 5, 94, 88, "#b1b1ad", 14)
            + rect(15, 9, 70, 24, "#c3c2bd", 10)
            + rect(17, 36, 66, 49, "#c9c8c2", 10)
            + '<path d="M12 32v47m76-47v47M23 80q27 7 54 0" stroke="#92938e" stroke-width=".8"/>'
        )
    if key in ("lagkapten", "micke", "linnmon", "tamholt", "69416884"):
        result = rect(1, 1, 98, 98, wood if key in ("lagkapten", "69416884") else white, 2)
        result += rect(
            4, 4, 92, 92, "#e1c9a5" if key in ("lagkapten", "69416884") else "#f7f5ef", 1
        )
        if key in ("lagkapten", "69416884"):
            result += (
                '<path d="M7 18q34-4 86 0M7 31q54 5 86 0M7 58q44-4 86 0M7 80q64 5 '
                '86 0" stroke="#bda580" stroke-width=".5" fill="none"/>'
            )
        if key == "micke":
            result += (
                '<circle cx="86" cy="10" r="3" fill="#a49d90"/><path d="M4 91h92m-'
                '20 1v5" stroke="#bab3a7"/><path d="M82 95h8" stroke="#888176"/>'
            )
        if key == "tamholt":
            result += (
                '<path d="m4 6 8 4m84-4-8 4M4 94l8-4m84 4-8-4" stroke="#c2a078" stroke-width="3"/>'
            )
        if key == "linnmon":
            result += (
                '<circle cx="7" cy="7" r="2" fill="#d5d3cb"/>'
                '<circle cx="93" cy="7" r="2" fill="#d5d3cb"/>'
            )
        return result
    if key in ("billy", "kallax", "trappedal-shelf"):
        result = rect(1, 1, 98, 98, wood if key == "trappedal-shelf" else white, 1)
        result += rect(5, 7, 90, 86, "#ddc29a" if key == "trappedal-shelf" else "#f7f5f0", 1)
        if key == "trappedal-shelf":
            result += (
                '<path d="M3 2v96m94-96v96M4 5h92M4 95h92" stroke="#514b44" stroke'
                '-width="2.5"/><path d="M10 24h80M10 61h80" stroke="#bf9c70" strok'
                'e-width=".5"/>'
            )
        if key == "kallax":
            result += '<path d="M48 5v90m4-90v90" stroke="#cdc9bd" stroke-width="1.7"/>'
        if key == "billy":
            result += '<path d="M7 87h86M7 12h86" stroke="#d5d0c4" stroke-width="1"/>'
        return result
    if key in ("kleppstad", "brimnes", "billund"):
        result = rect(1, 1, 98, 98, "#d5bd98" if key == "billund" else white, 1) + rect(
            4, 4, 92, 87, "#f3f0e9", 1
        )
        result += '<path d="M3 92h94M50 92v6" stroke="#b3aa99" stroke-width=".8"/>'
        result += rect(42, 94, 3, 1, "#82796c", 0.4) + rect(55, 94, 3, 1, "#82796c", 0.4)
        if key == "brimnes":
            result += '<path d="M7 8h86v78H7Z" stroke="#c8c4ba" stroke-width=".7" fill="none"/>'
        if key == "billund":
            result += '<path d="M3 5v84m94-84v84" stroke="#c9aa7d" stroke-width="2"/>'
        if key == "kleppstad":
            result += '<path d="M6 88h88" stroke="#ded9ce" stroke-width="1.2"/>'
        return result
    raise ValueError(f"No individual drawing for {key}")


def main() -> None:
    path = ROOT / "web/src/demo/products.json"
    products = [
        product
        for product in json.loads(path.read_text(encoding="utf-8"))
        if product["photo"].startswith("/")
    ]
    path.write_text(json.dumps(products, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    for product in products:
        svg = (
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100">'
            '<g stroke-linejoin="round">' + drawing(product["id"]) + "</g></svg>\n"
        )
        (ROOT / "web/public" / product["art"].lstrip("/")).write_text(svg, encoding="utf-8")
    print(f"Built {len(products)} individual Design V2 furniture assets.")


if __name__ == "__main__":
    main()
