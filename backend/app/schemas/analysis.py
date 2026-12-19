"""What the compatibility checker reports back: one result per check, plus a summary."""

from enum import StrEnum

from pydantic import BaseModel, ConfigDict, HttpUrl, computed_field

from app.schemas.parts import Category, SpecStatus


class Verdict(StrEnum):
    ERROR = "error"  # breaks a limit the manufacturer publishes
    WARNING = "warning"  # an estimate, or something to verify in the manual
    UNKNOWN = "unknown"  # the check couldn't run: a part or a spec is missing
    PASS = "pass"


class RadiatorPosition(StrEnum):
    """Where the user plans to mount an AIO's radiator."""

    FRONT = "front"
    TOP = "top"


class PartLink(BaseModel):
    """Where to look up the specs a check relied on."""

    model_config = ConfigDict(frozen=True)

    slug: str
    category: Category
    spec_source_url: HttpUrl
    manual_url: HttpUrl | None
    spec_status: SpecStatus


class CheckResult(BaseModel):
    model_config = ConfigDict(frozen=True)

    check_id: str
    title: str
    verdict: Verdict
    message: str
    math: str | None = None  # the sum behind an estimate, e.g. "120 + 285 + 80 = 485 W"
    fields_used: list[str] = []
    missing_fields: list[str] = []  # specs the maker doesn't publish: catalog to-do list
    missing_parts: list[Category] = []  # parts the user hasn't chosen yet
    missing_choices: list[str] = []  # other decisions still open, e.g. radiator position
    links: list[PartLink] = []


class SkippedCheck(BaseModel):
    """A check that doesn't apply, such as radiator size in a build with an air cooler."""

    model_config = ConfigDict(frozen=True)

    check_id: str
    title: str
    reason: str


class BuildReport(BaseModel):
    model_config = ConfigDict(frozen=True)

    results: list[CheckResult]
    not_applicable: list[SkippedCheck]

    @computed_field
    @property
    def counts(self) -> dict[Verdict, int]:
        return {v: sum(r.verdict is v for r in self.results) for v in Verdict}

    @computed_field
    @property
    def compatible(self) -> bool:
        """True only when at least one check ran and every one of them passed."""
        return bool(self.results) and all(r.verdict is Verdict.PASS for r in self.results)
