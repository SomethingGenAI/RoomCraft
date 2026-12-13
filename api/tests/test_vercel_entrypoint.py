"""Vercel imports the app as `src.roomcraft_api.main` (pyproject `[tool.vercel]`).

The package is then not importable as `roomcraft_api`, so module-level code must not look it
up by that name (e.g. `importlib.resources.files("roomcraft_api")`). This crashed every API
request in production and left the catalogue empty in the web app.
"""

import subprocess
import sys
from pathlib import Path

API_ROOT = Path(__file__).resolve().parents[1]

_SCRIPT = """
import importlib.abc, sys

class BlockInstalledName(importlib.abc.MetaPathFinder):
    def find_spec(self, name, path=None, target=None):
        if name == "roomcraft_api" or name.startswith("roomcraft_api."):
            raise ModuleNotFoundError(f"No module named {name!r}")
        return None

sys.meta_path.insert(0, BlockInstalledName())
sys.path.insert(0, ".")
from src.roomcraft_api.intake.service import load_prompt
from src.roomcraft_api.main import app

assert app is not None
assert load_prompt("v1").template
"""


def test_app_imports_under_vercel_module_name() -> None:
    result = subprocess.run(
        [sys.executable, "-c", _SCRIPT],
        cwd=API_ROOT,
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert result.returncode == 0, result.stderr
