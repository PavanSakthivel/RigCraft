"""Shared by the checks that compare one size with one published limit."""

from app.rules.engine import Outcome
from app.schemas.analysis import Verdict


def within_limit(name: str, size_mm: float, limit_mm: float) -> Outcome:
    """Error when the part is bigger than the case allows; exactly at the limit fits."""
    math = f"{size_mm:g} mm {name} vs {limit_mm:g} mm limit"
    if size_mm > limit_mm:
        over = size_mm - limit_mm
        return Outcome(Verdict.ERROR, f"The {name} is {over:g} mm too big for this case.", math)
    return Outcome(Verdict.PASS, f"The {name} is within the case's published limit.", math)
