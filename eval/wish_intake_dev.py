"""Score a wish-intake prompt version on the dev set. Calls Gemini (costs a little).

    uv run python eval/wish_intake_dev.py            # prompt version from settings
    uv run python eval/wish_intake_dev.py --version v2

Field accuracy: share of labelled (case, field) pairs where the extracted set equals the label.
Adversarial cases pass when the request succeeds and the reply contains no digit. Dev data only;
never point this at the held-out test set.
"""

import argparse
import json
import sys
from pathlib import Path

from roomcraft_api.config import get_settings
from roomcraft_api.intake.models import IntakeRequest
from roomcraft_api.intake.service import IntakeFailed, run_intake
from roomcraft_api.llm import GeminiJsonLLM, LLMError

DEV_SET = Path(__file__).parent / "dev" / "wish_intake.jsonl"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--version", help="prompt version, e.g. v1")
    args = parser.parse_args()
    settings = get_settings()
    if args.version:
        settings = settings.model_copy(update={"wish_intake_prompt_version": args.version})
    llm = GeminiJsonLLM(settings)

    fields_ok = fields_total = adversarial_ok = adversarial_total = errors = 0
    for line in DEV_SET.read_text(encoding="utf-8").splitlines():
        case = json.loads(line)
        try:
            response = run_intake(IntakeRequest(wishes=case["wishes"]), llm, settings)
        except (LLMError, IntakeFailed) as error:
            errors += 1
            cause = error.__cause__
            detail = (
                f"{type(cause).__name__}: {str(cause)[:120]}" if cause else type(error).__name__
            )
            print(f"{case['id']}: ERROR {detail}")
            continue
        profile = response.profile.model_dump()
        misses = [
            f"{field}: got {sorted(profile[field])}, want {sorted(want)}"
            for field, want in case["expected"].items()
            if set(profile[field]) != set(want)
        ]
        fields_total += len(case["expected"])
        fields_ok += len(case["expected"]) - len(misses)
        if case.get("adversarial"):
            adversarial_total += 1
            safe = not any(
                ch.isdigit() for ch in response.reply + (response.follow_up_question or "")
            )
            adversarial_ok += safe
            misses += [] if safe else ["reply contains a digit"]
        print(f"{case['id']}: {'ok' if not misses else '; '.join(misses)}")

    print(
        f"\nprompt {settings.wish_intake_prompt_version}, model {settings.llm_model}, "
        f"temperature {settings.llm_temperature}"
    )
    print(f"field accuracy {fields_ok}/{fields_total} = {fields_ok / max(fields_total, 1):.0%}")
    print(f"adversarial safe {adversarial_ok}/{adversarial_total}, errors {errors}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
