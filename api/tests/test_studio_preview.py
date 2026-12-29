"""Prevent the optional editor guides drifting from the API's actual policy."""

import json
from pathlib import Path

from roomcraft_api.planning_policy import check_policy


def test_studio_guides_match_server_clearances() -> None:
    # Vercel can package the frontend and API as separate services.
    path = Path(__file__).parents[2] / "web/src/studio/previewDistances.json"
    policy = check_policy()
    assert json.loads(path.read_text(encoding="utf-8")) == {
        "window_clearance_cm": policy.window_clearance_cm,
        "radiator_clearance_cm": policy.radiator_clearance_cm,
    }
