from app.rules.engine import Outcome, check
from app.rules.limits import within_limit
from app.schemas.analysis import Verdict
from app.schemas.parts import CoolerType


@check(
    id="radiator-thickness",
    title="Radiator thickness",
    needs=["cooler.radiator_thickness_mm", "cooler.fan_thickness_mm", "build.radiator_position"],
    optional=["case.front_rad_max_thickness_mm", "case.top_rad_max_thickness_mm"],
    applies_if={"cooler.cooler_type": CoolerType.AIO},
)
def radiator_thickness(specs):
    position = specs["build.radiator_position"]
    field = f"case.{position}_rad_max_thickness_mm"
    limit = specs[field]
    if limit is None:
        return Outcome(Verdict.UNKNOWN, f"Not published: {field}.")
    radiator, fans = specs["cooler.radiator_thickness_mm"], specs["cooler.fan_thickness_mm"]
    outcome = within_limit("radiator with its fans", radiator + fans, limit)
    return Outcome(
        outcome.verdict,
        outcome.message,
        f"{radiator:g} mm radiator + {fans:g} mm fans = {outcome.math}",
    )
