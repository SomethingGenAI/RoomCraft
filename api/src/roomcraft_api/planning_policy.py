"""Trusted fit and clearance policy for the planning API and product previews."""

import json
from functools import lru_cache
from pathlib import Path

from roomcraft_schema.checking import CheckPolicy

POLICY_FILE = Path(__file__).resolve().parent / "policies" / "check_policy.v2.json"


@lru_cache(maxsize=1)
def check_policy() -> CheckPolicy:
    data = json.loads(POLICY_FILE.read_text())
    data.pop("_note", None)
    return CheckPolicy.model_validate(data)
