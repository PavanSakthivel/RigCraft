from app.rules.engine import Outcome, check
from app.schemas.analysis import Verdict
from app.schemas.parts import CoolerType


@check(
    id="radiator-size",
    title="Radiator size and position",
    needs=[
        "cooler.radiator_size_mm",
        "build.radiator_position",
        "case.front_radiator_sizes_mm",
        "case.top_radiator_sizes_mm",
    ],
    applies_if={"cooler.cooler_type": CoolerType.AIO},
)
def radiator_size(specs):
    size, position = specs["cooler.radiator_size_mm"], specs["build.radiator_position"]
    supported = specs[f"case.{position}_radiator_sizes_mm"]
    if size in supported:
        return Outcome(Verdict.PASS, f"The case takes a {size} mm radiator at the {position}.")
    if not supported:
        return Outcome(Verdict.ERROR, f"The case takes no radiator at the {position}.")
    sizes = ", ".join(str(s) for s in supported)
    return Outcome(
        Verdict.ERROR,
        f"The radiator is {size} mm, but the {position} of the case only takes {sizes} mm.",
    )
