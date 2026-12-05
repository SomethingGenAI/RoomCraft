"""Write JSON Schema files from the Pydantic models.

python scripts/export_json_schema.py          # write schema/json/*.json
python scripts/export_json_schema.py --check  # fail if the files are out of date
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from pydantic.json_schema import models_json_schema

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from roomcraft_schema import (  # noqa: E402
    AlternativeSearchResult,
    CatalogueFile,
    CatalogueMedia,
    CatalogueRAGContext,
    CatalogueRecommendationRequest,
    CatalogueRecommendations,
    CatalogueValidation,
    CatalogueView,
    CheckReport,
    EmbeddingVector,
    FengShuiConfig,
    FengShuiReport,
    IntakeRequest,
    IntakeResponse,
    ManualPlanRequest,
    Plan,
    PlanRequest,
    PlanResponse,
    RankingResult,
    RecoveryResult,
    Room,
    SolveLimits,
    SolveResult,
    StyleRecommendationsRequest,
    StyleRecommendationsResponse,
    VerificationContext,
)

OUT = ROOT / "json"


def _strip_field_titles(node: object, keep: bool = True):
    """Drop Pydantic's auto-generated per-field titles; keep titles of models ($defs and root).

    Otherwise TypeScript generators turn every field into its own type alias (WCm1, Id5, ...).
    """
    if isinstance(node, dict):
        out = {}
        for key, value in node.items():
            if key == "title" and not keep:
                continue
            if key == "$defs":
                out[key] = {name: _strip_field_titles(d, keep=True) for name, d in value.items()}
            elif key == "properties":
                # Property names are data, including a real field named "title". Only
                # strip the metadata inside each property's schema descriptor.
                out[key] = {name: _strip_field_titles(d, keep=False) for name, d in value.items()}
            else:
                out[key] = _strip_field_titles(value, keep=False)
        return out
    if isinstance(node, list):
        return [_strip_field_titles(v, keep=False) for v in node]
    return node


def render() -> dict[str, str]:
    files: dict[str, str] = {}
    models = (
        (Room, "room"),
        (Plan, "plan"),
        (IntakeRequest, "intake-request"),
        (IntakeResponse, "intake-response"),
        (PlanRequest, "plan-request"),
        (PlanResponse, "plan-response"),
        (ManualPlanRequest, "manual-plan-request"),
        (VerificationContext, "verification-context"),
        (CheckReport, "check-report"),
        (SolveLimits, "solve-limits"),
        (SolveResult, "solve-result"),
        (FengShuiConfig, "feng-shui-config"),
        (FengShuiReport, "feng-shui-report"),
        (RecoveryResult, "recovery-result"),
        (CatalogueFile, "catalogue"),
        (CatalogueView, "catalogue-view"),
        (StyleRecommendationsRequest, "style-recommendations-request"),
        (StyleRecommendationsResponse, "style-recommendations-response"),
        (CatalogueMedia, "catalogue-media"),
        (CatalogueRecommendationRequest, "catalogue-recommendation-request"),
        (CatalogueRecommendations, "catalogue-recommendations"),
        (CatalogueRAGContext, "catalogue-rag-context"),
        (CatalogueValidation, "catalogue-validation"),
        (EmbeddingVector, "embedding-vector"),
        (RankingResult, "ranking-result"),
        (AlternativeSearchResult, "alternative-search-result"),
    )
    for model, name in models:
        schema = _strip_field_titles(model.model_json_schema(mode="validation"))
        schema = {
            "$schema": "https://json-schema.org/draft/2020-12/schema",
            "$id": f"roomcraft/{name}.schema.json",
            **schema,
        }
        files[f"{name}.schema.json"] = json.dumps(schema, indent=2, ensure_ascii=False) + "\n"

    # One bundle, so the single TypeScript file has no duplicate types.
    _, bundle = models_json_schema(
        [(model, "validation") for model, _ in models], title="RoomCraftSchema"
    )
    bundle = _strip_field_titles(bundle)
    bundle = {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "$id": "roomcraft/bundle.schema.json",
        **bundle,
    }
    files["bundle.schema.json"] = json.dumps(bundle, indent=2, ensure_ascii=False) + "\n"
    return files


def main() -> int:
    check = "--check" in sys.argv
    stale = []
    OUT.mkdir(exist_ok=True)
    for name, text in render().items():
        path = OUT / name
        if check:
            if not path.exists() or path.read_text(encoding="utf-8") != text:
                stale.append(name)
        else:
            path.write_text(text, encoding="utf-8", newline="\n")
    if stale:
        print(
            f"Out of date: {', '.join(stale)}. Run: python scripts/export_json_schema.py",
            file=sys.stderr,
        )
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
