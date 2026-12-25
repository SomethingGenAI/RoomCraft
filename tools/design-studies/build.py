"""Regenerate the 200 original design studies and validate their local SVG assets."""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PUBLIC = ROOT / "web" / "public" / "design-studies"
FAMILIES = ("agent-a", "agent-b", "agent-c", "agent-d")
FAVORITES = {
    1,
    8,
    12,
    15,
    18,
    19,
    20,
    25,
    29,
    32,
    34,
    35,
    39,
    42,
    43,
    92,
    134,
    139,
    149,
    154,
    160,
    167,
    194,
    195,
    200,
}


def build(regenerate: bool = True) -> None:
    studies = []
    for family in FAMILIES:
        output = PUBLIC / family
        if regenerate:
            subprocess.run(
                [
                    sys.executable,
                    str(Path(__file__).parent / family / "generate.py"),
                    "--output",
                    str(output),
                ],
                check=True,
            )
        entries = json.loads((output / "manifest.json").read_text(encoding="utf-8"))
        for entry in entries:
            for mode in ("room", "furniture"):
                relative = Path(entry[mode])
                if relative.is_absolute() or ".." in relative.parts:
                    raise ValueError(f"Asset must be inside its family directory: {relative}")
                asset = output / relative
                tree = ET.parse(asset)
                ids = [node.attrib["id"] for node in tree.iter() if "id" in node.attrib]
                if len(ids) != len(set(ids)):
                    raise ValueError(f"Duplicate SVG IDs: {asset}")
                for node in tree.iter():
                    if node.tag.rsplit("}", 1)[-1] in ("script", "foreignObject"):
                        raise ValueError(f"Unexpected active SVG content: {asset}")
                    for key, value in node.attrib.items():
                        if key.rsplit("}", 1)[-1] == "href" and not value.startswith("#"):
                            raise ValueError(f"External asset in {asset}")
                entry[mode] = f"{family}/{relative.as_posix()}"
            entry["id"] = str(entry["id"]).zfill(3)
            entry["family"] = family
            entry["favorite"] = int(entry["id"]) in FAVORITES
            if int(entry["id"]) in (134, 149):
                entry["description"] += " Tisch um 20 Prozent verkleinert."
            studies.append(entry)
    studies.sort(key=lambda study: int(study["id"]))
    if [study["id"] for study in studies] != [f"{index:03}" for index in range(1, 201)]:
        raise ValueError("Exactly 200 unique, consecutive design IDs are required.")
    for mode in ("room", "furniture"):
        hashes = {hashlib.sha256((PUBLIC / s[mode]).read_bytes()).digest() for s in studies}
        if len(hashes) != 200:
            raise ValueError(f"Repeated {mode} SVG output")
    (PUBLIC / "manifest.json").write_text(
        json.dumps(studies, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print("Validated 200 studies, 400 self-contained SVGs and the combined gallery manifest.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--validate-only",
        action="store_true",
        help="Validate existing assets without regenerating them.",
    )
    build(regenerate=not parser.parse_args().validate_only)
