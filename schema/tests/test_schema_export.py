"""Generated consumers must retain real fields named title in closed object schemas."""

import json
import runpy
from pathlib import Path


def test_export_preserves_product_titles_without_field_title_metadata() -> None:
    exporter = runpy.run_path(
        str(Path(__file__).resolve().parents[1] / "scripts/export_json_schema.py")
    )
    files = exporter["render"]()
    catalogue = json.loads(files["catalogue.schema.json"])
    product = catalogue["$defs"]["CatalogueProduct"]
    assert "title" in product["required"]
    assert product["properties"]["title"]["type"] == "string"
    assert "title" not in product["properties"]["title"]
    view = json.loads(files["catalogue-view.schema.json"])["$defs"]["CatalogueProductView"]
    assert view["properties"]["title"]["type"] == "string"
