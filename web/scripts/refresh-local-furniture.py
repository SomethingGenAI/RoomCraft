"""Read public retailer product metadata; refresh local presentation photos only."""

import argparse
import html
import json
import re
import subprocess
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--curl", default="curl")
    args = parser.parse_args()
    path = ROOT / "web/src/demo/products.json"
    products = json.loads(path.read_text(encoding="utf-8"))

    def fetch(url: str) -> bytes:
        return subprocess.check_output(
            [args.curl, "-fsSL", "--max-time", "20", url], stderr=subprocess.DEVNULL
        )

    def observe(product: dict) -> dict:
        result = {
            "id": product["id"],
            "url": product["url"],
            "accessed_at": datetime.now(UTC).isoformat(),
            "status": "unavailable",
        }
        try:
            page = fetch(product["url"]).decode("utf-8")
            metadata = []
            for block in re.findall(
                r'<script[^>]+type=["\']application/ld\+json["\'][^>]*>(.*?)</script>', page, re.S
            ):
                try:
                    metadata.append(json.loads(html.unescape(block)))
                except ValueError:
                    continue

            def walk(value: object) -> list[dict]:
                if isinstance(value, dict):
                    return ([value] if value.get("@type") == "Product" else []) + [
                        item for child in value.values() for item in walk(child)
                    ]
                if isinstance(value, list):
                    return [item for child in value for item in walk(child)]
                return []

            items = walk(metadata)
            if not items:
                result["status"] = "no_product_metadata"
                return result
            data = items[0]
            result.update(
                status="observed",
                name=data.get("name"),
                mpn=data.get("mpn"),
                offers=data.get("offers"),
                dimensions={key: data.get(key) for key in ("width", "depth", "height")},
            )
            image = data.get("image")
            if isinstance(image, list):
                image = image[0]
            if isinstance(image, dict):
                image = image.get("url")
            if isinstance(image, str) and image.startswith("https://"):
                photo = fetch(image)
                if len(photo) > 500 and not photo.lstrip().startswith(b"<"):
                    # Preserve the decoded image format's actual extension.
                    extension = (
                        ".jpg"
                        if photo.startswith(b"\xff\xd8")
                        else ".png"
                        if photo.startswith(b"\x89PNG")
                        else ".webp"
                    )
                    relative = f"/demo/photos/{product['id']}{extension}"
                    (ROOT / "web/public" / relative.lstrip("/")).write_bytes(photo)
                    product["photo"] = relative
                    result.update(image_url=image, downloaded_image=relative)
            offers = data.get("offers", {})
            if isinstance(offers, list):
                offers = offers[0] if offers else {}
            if offers.get("priceCurrency") == "EUR" and offers.get("price") is not None:
                product["priceCents"] = round(float(offers["price"]) * 100)
                product["observedAt"] = result["accessed_at"]
        except (OSError, ValueError, subprocess.SubprocessError, KeyError, TypeError):
            pass
        return result

    with ThreadPoolExecutor(max_workers=6) as pool:
        observations = list(pool.map(observe, products))
    path.write_text(json.dumps(products, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (path.parent / "source-observations.json").write_text(
        json.dumps(observations, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(
        f"Observed {sum(item['status'] == 'observed' for item in observations)}/{len(products)} "
        f"retailer pages; downloaded {sum('downloaded_image' in item for item in observations)} "
        "photos."
    )


if __name__ == "__main__":
    main()
