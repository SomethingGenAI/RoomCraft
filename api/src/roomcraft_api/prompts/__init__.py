"""Versioned prompt templates (ROO-94).

Each prompt is a file ``<name>.v<version>.md`` in this folder: a front matter block between
``---`` lines (prompt, version, purpose, placeholders, ...) and the template text with named
``{{placeholder}}`` fields (course practices, "Prompts").

Every value is treated as data: ``<`` and ``>`` are escaped, so user or retailer text cannot
close a delimiter tag such as ``</user_wish>`` and continue as instructions. Values are inserted
in one pass and never re-scanned, so a value containing ``{{budget}}`` stays literal. This
supports, but does not replace, the code checks on every tool call (AGENTS.md).
"""

from __future__ import annotations

import json
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

PROMPT_DIR = Path(__file__).resolve().parent
_NAME = re.compile(r"^[a-z][a-z0-9_]*$")
_PLACEHOLDER = re.compile(r"\{\{([a-z][a-z0-9_]*)\}\}")

PromptValue = str | int | float | bool | Mapping[str, object] | Sequence[object] | None


class PromptError(ValueError):
    """A prompt file is missing or malformed, or render() got the wrong placeholders."""


@dataclass(frozen=True)
class Prompt:
    name: str
    version: int
    meta: dict[str, str]
    template: str
    placeholders: frozenset[str]

    @property
    def id(self) -> str:
        """Stable identifier for logs and the prompt-version evidence, e.g. "agent_system.v1"."""
        return f"{self.name}.v{self.version}"

    def render(self, **values: PromptValue) -> str:
        """Fill every placeholder. Missing or unknown placeholders raise PromptError."""
        missing = self.placeholders - values.keys()
        extra = values.keys() - self.placeholders
        if missing or extra:
            raise PromptError(
                f"{self.id}: missing placeholders {sorted(missing)}, unknown {sorted(extra)}"
            )
        rendered = {key: _as_data(value) for key, value in values.items()}
        return _PLACEHOLDER.sub(lambda m: rendered[m.group(1)], self.template)


def _as_data(value: PromptValue) -> str:
    if isinstance(value, str):
        text = value
    elif value is None:
        text = "none"
    else:
        text = json.dumps(value, ensure_ascii=False, sort_keys=True)
    return text.replace("<", "&lt;").replace(">", "&gt;")


def _parse(name: str, version: int, raw: str) -> Prompt:
    parts = raw.split("---\n", 2)
    if len(parts) != 3 or parts[0].strip():
        raise PromptError(f"{name}.v{version}: missing front matter")
    meta: dict[str, str] = {}
    for line in parts[1].splitlines():
        if line.strip():
            key, sep, value = line.partition(":")
            if not sep:
                raise PromptError(f"{name}.v{version}: bad front matter line {line!r}")
            meta[key.strip()] = value.strip()
    template = parts[2].lstrip("\n")
    found = frozenset(_PLACEHOLDER.findall(template))
    declared = frozenset(p.strip() for p in meta.get("placeholders", "").split(",") if p.strip())
    if meta.get("prompt") != name or meta.get("version") != str(version):
        raise PromptError(f"{name}.v{version}: front matter names another prompt or version")
    if found != declared:
        raise PromptError(
            f"{name}.v{version}: template uses {sorted(found)}, declares {sorted(declared)}"
        )
    return Prompt(name, version, meta, template, found)


@lru_cache
def load_prompt(name: str, version: int) -> Prompt:
    """Load ``<name>.v<version>.md`` from this folder."""
    if not _NAME.fullmatch(name) or not isinstance(version, int) or version < 1:
        raise PromptError(f"invalid prompt name or version: {name!r}, {version!r}")
    path = PROMPT_DIR / f"{name}.v{version}.md"
    if not path.is_file():
        raise PromptError(f"prompt file not found: {path.name}")
    return _parse(name, version, path.read_text(encoding="utf-8"))
