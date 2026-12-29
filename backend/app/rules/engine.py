"""The rules engine: runs compatibility checks and never passes one it couldn't run.

A check is a small function that declares the spec fields it needs:

    @check(
        id="cooler-height",
        title="Cooler height",
        needs=["cooler.height_mm", "case.max_cooler_height_mm"],
        applies_if={"cooler.cooler_type": CoolerType.AIR},
    )
    def cooler_height(specs):
        ...
        return Outcome(Verdict.PASS, "The cooler fits.")

The engine works out whether the check can run. The function is only called when every
needed spec is there, and it only sees the fields it declared, so it can't quietly
depend on a spec that might be missing.

Besides specs, a check can declare "build.radiator_position": a choice the user makes
that isn't a property of any part.
"""

from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from typing import Any

from app.schemas.analysis import (
    BuildReport,
    CheckResult,
    PartLink,
    RadiatorPosition,
    SkippedCheck,
    Verdict,
)
from app.schemas.parts import SPEC_MODELS, Category, PartRecord

# A build can hold several of these; every other category is limited to one part.
MULTIPLE_ALLOWED = {Category.STORAGE}

# Choices that belong to the build rather than to a part.
BUILD_CHOICES = {"build.radiator_position"}


class Build:
    """The parts a user has chosen so far, and how they plan to mount them."""

    def __init__(
        self, parts: Iterable[PartRecord], radiator_position: RadiatorPosition | None = None
    ):
        self.radiator_position = radiator_position
        self._parts: dict[Category, list[PartRecord]] = {}
        for part in parts:
            chosen = self._parts.setdefault(part.category, [])
            if chosen and part.category not in MULTIPLE_ALLOWED:
                raise ValueError(f"a build can only have one {part.category}")
            chosen.append(part)

    def parts_in(self, category: Category) -> list[PartRecord]:
        return self._parts.get(category, [])

    def value(self, field: str) -> Any:
        """Look up "gpu.length_mm". None means the maker doesn't publish it.

        For storage this is a list with one value per drive, or None if any drive
        lacks the spec. For a build choice, None means it is still open.
        """
        if field in BUILD_CHOICES:
            return getattr(self, field.removeprefix("build."))
        category, name = split_field(field)
        values = [getattr(part.specs, name) for part in self.parts_in(category)]
        if category in MULTIPLE_ALLOWED:
            return None if None in values else values
        return values[0]


@dataclass(frozen=True)
class Outcome:
    """What a check function returns; the engine adds the fields and links."""

    verdict: Verdict
    message: str
    math: str | None = None


CheckFunction = Callable[[dict[str, Any]], Outcome]


@dataclass(frozen=True)
class Check:
    id: str
    title: str
    needs: tuple[str, ...]  # any of these missing -> Unknown
    optional: tuple[str, ...]  # passed as None when missing; the function decides
    applies_if: Mapping[str, Any]  # every field must equal its value, or the check is n/a
    run: CheckFunction

    @property
    def fields(self) -> list[str]:
        """Every declared field once, in the order it was declared."""
        return list(dict.fromkeys([*self.applies_if, *self.needs, *self.optional]))


def split_field(field: str) -> tuple[Category, str]:
    """Split "gpu.length_mm" and make sure that spec exists, so typos fail loudly."""
    category_name, _, name = field.partition(".")
    try:
        category = Category(category_name)
    except ValueError:
        raise ValueError(f"'{field}': no part category '{category_name}'") from None
    if name not in SPEC_MODELS[category].model_fields:
        raise ValueError(f"'{field}': {category} parts have no spec '{name}'")
    return category, name


def check(
    *,
    id: str,
    title: str,
    needs: Iterable[str],
    optional: Iterable[str] = (),
    applies_if: Mapping[str, Any] | None = None,
) -> Callable[[CheckFunction], Check]:
    """Turn a function into a Check. Bad field names fail here, when the app starts."""

    def wrap(function: CheckFunction) -> Check:
        new_check = Check(id, title, tuple(needs), tuple(optional), applies_if or {}, function)
        if not new_check.needs:
            raise ValueError(f"check '{id}' must declare the fields it needs")
        for field in new_check.fields:
            if field not in BUILD_CHOICES:
                split_field(field)
        for field in new_check.applies_if:
            if field not in BUILD_CHOICES and split_field(field)[0] in MULTIPLE_ALLOWED:
                raise ValueError(f"'{field}': applies_if needs a category with one part")
        return new_check

    return wrap


def run_check(build: Build, item: Check) -> CheckResult | SkippedCheck:
    spec_fields = [field for field in item.fields if field not in BUILD_CHOICES]
    categories = list(dict.fromkeys(split_field(field)[0] for field in spec_fields))
    links = [
        PartLink(
            slug=part.slug,
            category=part.category,
            spec_source_url=part.spec_source_url,
            manual_url=part.manual_url,
            spec_status=part.spec_status,
        )
        for category in categories
        for part in build.parts_in(category)
    ]

    for field, wanted in item.applies_if.items():
        chosen = field in BUILD_CHOICES or build.parts_in(split_field(field)[0])
        value = build.value(field) if chosen else None
        # A missing part or spec can't show that a check doesn't apply; those end up Unknown.
        if value is not None and value != wanted:
            return SkippedCheck(
                check_id=item.id,
                title=item.title,
                reason=f"Only applies when {field} is {wanted}; here it is {value}.",
            )

    missing_parts = [category for category in categories if not build.parts_in(category)]
    if missing_parts:
        return CheckResult(
            check_id=item.id,
            title=item.title,
            verdict=Verdict.UNKNOWN,
            message=f"Choose these parts to run this check: {', '.join(missing_parts)}.",
            missing_parts=missing_parts,
            links=links,
        )

    specs = {field: build.value(field) for field in item.fields}
    missing = [field for field, value in specs.items() if value is None]

    used = [field for field in item.fields if field not in missing]
    blocking = [field for field in missing if field in item.needs or field in item.applies_if]
    unpublished = [field for field in blocking if field not in BUILD_CHOICES]
    if unpublished:
        outcome = Outcome(Verdict.UNKNOWN, f"Not published: {', '.join(unpublished)}.")
    elif blocking:
        outcome = Outcome(Verdict.UNKNOWN, f"Still to decide: {', '.join(blocking)}.")
    else:
        outcome = item.run(specs)

    return CheckResult(
        check_id=item.id,
        title=item.title,
        verdict=outcome.verdict,
        message=outcome.message,
        math=outcome.math,
        fields_used=used,
        missing_fields=[field for field in missing if field not in BUILD_CHOICES],
        missing_choices=[field for field in missing if field in BUILD_CHOICES],
        links=links,
    )


def run_checks(build: Build, checks: Iterable[Check]) -> BuildReport:
    """Run every check. Each one ends up in the report, either as a result or as n/a."""
    outcomes = [run_check(build, item) for item in checks]
    return BuildReport(
        results=[o for o in outcomes if isinstance(o, CheckResult)],
        not_applicable=[o for o in outcomes if isinstance(o, SkippedCheck)],
    )
