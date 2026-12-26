"""Catalogue selection changes that a verified chat edit must actually deliver."""

from __future__ import annotations

import re
from collections.abc import Collection
from dataclasses import dataclass
from itertools import permutations
from typing import Literal

from roomcraft_schema import CatalogueFile, CatalogueItem, Plan
from roomcraft_schema.catalogue import CatalogueValidation
from roomcraft_schema.plan import ProductSnapshot

from .llm_tasks import EditDecision


class UnclearEdit(ValueError):
    """A user-facing reason the requested operations cannot safely be applied."""


@dataclass(frozen=True)
class SelectionEdit:
    retained: frozenset[str]
    # One set of eligible new SKUs per add or swap. EditCommand bounds this to three.
    choices: tuple[frozenset[str], ...]

    def matches(self, product_ids: Collection[str]) -> bool:
        selected = set(product_ids)
        added = selected - self.retained
        if (
            len(selected) != len(product_ids)
            or not self.retained <= selected
            or len(added) != len(self.choices)
        ):
            return False
        return any(
            all(sku in choices for sku, choices in zip(order, self.choices, strict=True))
            for order in permutations(added)
        )


def _fits_change(change: str, old: ProductSnapshot, new: ProductSnapshot) -> bool:
    if change == "cheaper":
        return new.price_cents < old.price_cents
    # Compare floor dimensions irrespective of facing. A narrower but deeper desk
    # is not unambiguously smaller. Height is not a floor-space saving.
    a = sorted((old.w_cm, old.d_cm))
    b = sorted((new.w_cm, new.d_cm))
    if change == "smaller":
        return b != a and b[0] <= a[0] and b[1] <= a[1]
    if change == "larger":
        return b != a and b[0] >= a[0] and b[1] >= a[1]
    return True


# Typed interpretation supplies the operations. For explicit instructions, cross-check
# the named actions, targets and comparison before accepting that interpretation.
_ACTIONS = {
    "add": r"add|include",
    "remove": r"remove|delete|drop|take out|get rid of",
    "swap": r"swap|switch|replace|exchange",
}
_CHANGES = {"smaller": r"smaller", "larger": r"larger|bigger", "cheaper": r"cheaper|less expensive"}
_CLAUSES = re.compile(
    r"[;.!?,]|\b(?:but|while|then)\b|\band\s+(?=(?:add|include|remove|delete|drop|replace|"
    r"swap|exchange|switch|keep|leave|make|use|move|rotate|find)\b)",
    re.I,
)


def _names(text: str, phrase: str) -> bool:
    return bool(re.search(rf"(?<!\w){re.escape(phrase)}(?!\w)", text, re.I))


# Words after these name where a piece goes, not what is requested ("a lamp next to the bed").
_LOCATION = re.compile(
    r"\b(?:next to|beside|near|by|behind|in front of|opposite|under|underneath|above|"
    r"across from|between|facing|against|close to|at)\b.*",
    re.I | re.S,
)


def _object_text(clause: str) -> str:
    return _LOCATION.sub("", clause)


def _category_mentions(text: str, categories: set[str]) -> list[tuple[str, bool]]:
    """(category, plural) per named piece. A category word directly before another one is a
    modifier ("desk chair", "desk lamp"), so only the last word of such a name counts."""
    # Match the longest name first ("shoe storage bench" before "bench").
    aliases = {c.replace("_", " "): c for c in categories}
    if "floor_lamp" in categories:
        aliases.setdefault("lamp", "floor_lamp")
    if not aliases:
        return []
    pattern = "|".join(re.escape(word) for word in sorted(aliases, key=len, reverse=True))
    found = list(re.finditer(rf"(?<!\w)({pattern})(e?s)?(?!\w)", text, re.I))
    return [
        (aliases[m[1].lower()], bool(m[2]))
        for n, m in enumerate(found)
        if n + 1 == len(found) or text[m.end() : found[n + 1].start()].strip()
    ]


def _named_categories(text: str, categories: set[str]) -> set[str]:
    return {category for category, _ in _category_mentions(_object_text(text), categories)}


def _without_modifiers(text: str, categories: set[str]) -> str:
    """Drop category words used as modifiers so "the desk chair" names only the chair."""
    aliases = [c.replace("_", " ") for c in categories] + ["lamp"]
    pattern = "|".join(re.escape(word) for word in sorted(aliases, key=len, reverse=True))
    return re.sub(rf"(?<!\w)(?:{pattern})\s+(?=(?:{pattern})(?!\w))", "", text, flags=re.I)


def check_swap_category(clause: str, current_category: str, categories: set[str]) -> None:
    destination = re.search(
        r"\b(?:swap|switch|replace|exchange)\b.+?\b(?:for|with|to)\s+(.+)", clause, re.I
    )
    if destination and _named_categories(destination[1], categories) - {current_category}:
        raise UnclearEdit("To change furniture categories, request a removal and an addition.")


_SELECTION_WORDS = re.compile(
    r"\b(?:add|include|remove|delete|drop|replace|swap|switch|trade|buy|take out|get rid of|"
    r"without(?!\s+(?:moving|changing|replacing|removing|adding|disturbing)\b)|"
    r"exchange|smaller|larger|bigger|cheaper|less expensive)\b",
    re.I,
)
_NEGATION = re.compile(r"\b(?:not|never|no|don't|do not|nothing)\b", re.I)


def edit_signal(
    message: str, plan_categories: set[str], categories: set[str]
) -> Literal["none", "weak", "strong"]:
    """How a chat edit is routed, decided in code before any model call.

    strong: an explicit selection change ("add", "swap", "a cheaper desk"); it must be
    interpreted and verified as an edit. weak: it names furniture the plan lacks ("put a lamp
    by the bed"); it is interpreted, but may fall back to the planner. none: layout or taste
    only ("move the desk", "not cheaper, just move the chair"); it goes to the planner.
    """
    for clause in _CLAUSES.split(message):
        for match in _SELECTION_WORDS.finditer(clause):
            if not _NEGATION.search(clause[: match.start()]):
                return "strong"
        # "another desk" or "a different small chair", but not "a different arrangement".
        for match in re.finditer(r"\b(?:another|different|new)\s+(.+)", clause, re.I):
            following = " ".join(match[1].split()[:3])
            if _category_mentions(following, categories) and not _NEGATION.search(
                clause[: match.start()]
            ):
                return "strong"
    mentioned = {
        c for c, _ in _category_mentions(_without_modifiers(message, categories), categories)
    }
    return "weak" if mentioned - plan_categories else "none"


_NUMBERS = {"one": 1, "two": 2, "three": 3}


def _check_add_counts(
    clause: str, mentions: list[tuple[str, bool]], added: list[str | None]
) -> None:
    """One addition per singular mention ("add a lamp"); a number word sets the count."""
    requested = {category for category, _ in mentions}
    number = re.search(r"\b(?:add|include)\s+(one|two|three|\d+)\b", clause, re.I)
    if number and len(requested) == 1:
        expected = {next(iter(requested)): _NUMBERS.get(number[1].lower()) or int(number[1])}
    else:
        plural = {category for category, many in mentions if many}
        expected = {category: 1 for category in requested - plural}
    if any(added.count(category) != count for category, count in expected.items()):
        raise UnclearEdit("Confirm how many items to add.")


def _check_named_operations(
    decision: EditDecision,
    message: str,
    names: dict[str, tuple[str, str]],
    available_categories: set[str],
) -> set[str]:
    covered = set()
    keep = set()
    explicit = False
    for clause in _CLAUSES.split(message):
        actions = {
            action
            for action, pattern in _ACTIONS.items()
            if re.search(rf"\b(?:{pattern})\b", clause, re.I)
        }
        changes = {
            change
            for change, pattern in _CHANGES.items()
            if re.search(rf"\b(?:{pattern})\b", clause, re.I)
        }
        # "Use a cheaper desk" implies a swap; "add a cheaper lamp" stays an addition.
        if changes and not actions:
            actions.add("swap")
        named = _without_modifiers(_object_text(clause), available_categories)
        targets = {
            key
            for key, aliases in names.items()
            if any(_names(named, alias) for alias in (key, *aliases))
        }
        # An exact SKU/item reference disambiguates other pieces of the same category.
        identified = {
            key for key, aliases in names.items() if _names(named, key) or _names(named, aliases[0])
        }
        # A plain "keep my bed" in a selection edit preserves the product. Furnish
        # handles explicit position locks separately and verifies the exact pose.
        keep_target = re.fullmatch(r"\s*keep\s+(?:(?:my|the)\s+)?(.+?)\s*", clause, re.I)
        if keep_target:
            kept = {
                key
                for key, aliases in names.items()
                if keep_target[1].casefold() in {s.casefold() for s in (key, *aliases)}
            }
            keep.update(kept)
            covered.update(
                n
                for n, op in enumerate(decision.command.operations)
                if op.action == "pin" and op.item_id in kept
            )
        for action in actions:
            explicit = True
            matching = [
                (n, op)
                for n, op in enumerate(decision.command.operations)
                if op.action == action and (action != "swap" or not changes or op.change in changes)
            ]
            if not matching or re.search(r"\b(?:not|never|avoid|without|don't)\b", clause, re.I):
                raise UnclearEdit("Please restate the intended furniture changes explicitly.")
            if action == "add":
                mentions = _category_mentions(_object_text(clause), available_categories)
                requested = {category for category, _ in mentions}
                if not requested <= {op.category for _, op in matching}:
                    raise UnclearEdit("Confirm the furniture category to add.")
                matching = [
                    (n, op) for n, op in matching if not requested or op.category in requested
                ]
                _check_add_counts(clause, mentions, [op.category for _, op in matching])
            elif targets:
                requested = identified or targets
                if not requested <= {op.item_id for _, op in matching}:
                    raise UnclearEdit("Confirm which item should be removed or replaced.")
                matching = [(n, op) for n, op in matching if op.item_id in requested]
                if action == "swap" and len(matching) == 1:
                    category = names[matching[0][1].item_id][1].replace(" ", "_")
                    check_swap_category(clause, category, available_categories)
            covered.update(n for n, _ in matching)
    if explicit and len(covered) != len(decision.command.operations):
        raise UnclearEdit("Confirm each requested furniture change before applying it.")
    if not explicit:
        # No action verb to cross-check (e.g. "get me a different desk"): each operation's
        # target must still be named outside location phrases, so a wrong interpretation
        # such as "remove the chair" cannot be released.
        named = " ".join(
            _without_modifiers(_object_text(clause), available_categories)
            for clause in _CLAUSES.split(message)
        )
        mentioned = _named_categories(named, available_categories)
        for op in decision.command.operations:
            if op.action == "add":
                ok = op.category in mentioned
            elif op.action in {"remove", "swap"} and op.item_id in names:
                product_id, category = names[op.item_id]
                ok = category.replace(" ", "_") in mentioned or any(
                    _names(named, name) for name in (op.item_id, product_id)
                )
            else:
                continue
            if not ok:
                raise UnclearEdit("Confirm each requested furniture change before applying it.")
    return keep


def selection_edit(
    decision: EditDecision,
    message: str,
    previous: Plan,
    pins: frozenset[str],
    catalogue: CatalogueFile,
    validation: CatalogueValidation,
    excluded: Collection[str] = frozenset(),
) -> SelectionEdit:
    """The exact selection an edit must deliver.

    ``excluded`` holds products the agent may not propose (passed or with a disliked
    style). They never count as replacements, and an unpinned product that must stay
    cannot be one of them, so an impossible edit stops before any agent round.
    """
    if decision.needs_confirmation:
        raise UnclearEdit("Confirm changes to owned furniture in the Plan step.")
    if not decision.accepted or not decision.command.operations:
        raise UnclearEdit("Specify the item and whether to add, remove or replace it.")

    items = {item.id: item for item in previous.items if isinstance(item, CatalogueItem)}
    products = {p.id: p for p in catalogue.products}
    eligible = {a.product_id: a.snapshot for a in validation.assessments if a.eligible}
    original = {item.product_id for item in items.values()}
    if previous.catalogue_snapshot != validation.snapshot_id or any(
        eligible.get(item.product_id) != item.snapshot or not products[item.product_id].category
        for item in items.values()
    ):
        raise UnclearEdit("Refresh the current plan before editing its selection.")

    names = {
        i.id: (i.product_id, products[i.product_id].category.replace("_", " "))
        for i in items.values()
    }
    keep = _check_named_operations(
        decision, message, names, {p.category for p in catalogue.products if p.category}
    )
    retained = set(original)
    choices = []
    for op in decision.command.operations:
        if op.action == "pin" and op.item_id in keep and len(decision.command.operations) > 1:
            continue
        if op.action == "add":
            category = op.category
            old = None
        elif op.action in {"remove", "swap"}:
            item = items.get(op.item_id)
            if item is None or item.product_id not in retained:
                raise UnclearEdit("Specify a distinct current catalogue item for each edit.")
            if item.id in pins:
                raise UnclearEdit("Unpin the item before removing or replacing it.")
            if item.id in keep:
                raise UnclearEdit("Confirm whether to keep or change this item.")
            old = products[item.product_id]
            category = old.category
            if sum(products[i.product_id].category == category for i in items.values()) > 1:
                if not any(
                    re.search(rf"(?<!\w){re.escape(name)}(?!\w)", message, re.I)
                    for name in (item.id, item.product_id)
                ):
                    raise UnclearEdit("More than one item matches. Specify its item or product ID.")
            retained.remove(item.product_id)
            if op.action == "remove":
                if item.role == "must_have":
                    raise UnclearEdit("Update your must-haves before removing this item.")
                continue
        else:
            raise UnclearEdit(
                "Specify pin changes separately using a piece in the verified layout."
            )

        candidates = set()
        for sku, snapshot in eligible.items():
            product = products[sku]
            if sku in original or sku in excluded or product.category != category:
                continue
            if old is not None:
                if not _fits_change(op.change, eligible[old.id], snapshot):
                    continue
                if op.change == "different_style" and set(product.style_tags) == set(
                    old.style_tags
                ):
                    continue
                if op.change == "similar" and not set(product.style_tags).intersection(
                    old.style_tags
                ):
                    continue
            candidates.add(sku)
        if not candidates:
            raise UnclearEdit("No eligible catalogue product matches the requested change.")
        choices.append(frozenset(candidates))
    # Pinned products stay in the starting plan; other kept products must be proposable.
    unpinned = {items[key].product_id for key in items.keys() - pins}
    if retained & unpinned & set(excluded):
        raise UnclearEdit(
            "Remove or replace the furniture you passed on or disliked in the same edit."
        )
    return SelectionEdit(frozenset(retained), tuple(choices))
