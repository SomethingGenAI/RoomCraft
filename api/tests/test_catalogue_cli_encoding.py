"""Catalogue identity must not depend on the operating system's text locale."""

import json
import sys
from pathlib import Path

import pytest
from catalogue_fixtures import NOW, approve_record

from roomcraft_api.catalogue import catalogue_snapshot_id, main
from roomcraft_schema import CatalogueFile


def test_cli_preserves_utf8_approval_under_cp1252_locale(
    catalogue: CatalogueFile,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    catalogue.products[0].title = "Synthetic möbel für Räume"
    approve_record(catalogue.products[0])
    path = tmp_path / "catalogue.json"
    path.write_bytes(catalogue.model_dump_json().encode("utf-8"))
    read_text = Path.read_text

    def locale_read(self: Path, *args: object, **kwargs: object) -> str:
        if not args and "encoding" not in kwargs:
            kwargs["encoding"] = "cp1252"
        return read_text(self, *args, **kwargs)

    monkeypatch.setattr(Path, "read_text", locale_read)
    monkeypatch.setattr(
        sys, "argv", ["catalogue", str(path), "--at", NOW.isoformat(), "--postal-code", "80331"]
    )
    assert main() == 0
    report = json.loads(capsys.readouterr().out)
    assert report["snapshot_id"] == catalogue_snapshot_id(catalogue)
    assert report["assessments"][0]["eligible"]
