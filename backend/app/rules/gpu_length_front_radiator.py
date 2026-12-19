"""GPU length when an AIO radiator is mounted in front of it.

If the case maker publishes a limit for this, that limit decides. Otherwise the space
left is only an estimate, so the result is a Warning at most, never an Error or a Pass.
"""

from app.rules.engine import Outcome, check
from app.rules.limits import within_limit
from app.schemas.analysis import RadiatorPosition, Verdict
from app.schemas.parts import CoolerType


@check(
    id="gpu-length-front-radiator",
    title="GPU length with a front radiator",
    needs=["gpu.length_mm", "case.max_gpu_length_mm"],
    optional=[
        "case.max_gpu_length_with_front_rad_mm",
        "case.max_gpu_length_includes_front_fans",
        "cooler.radiator_thickness_mm",
        "cooler.fan_thickness_mm",
    ],
    applies_if={
        "cooler.cooler_type": CoolerType.AIO,
        "build.radiator_position": RadiatorPosition.FRONT,
    },
)
def gpu_length_front_radiator(specs):
    gpu = specs["gpu.length_mm"]
    published = specs["case.max_gpu_length_with_front_rad_mm"]
    if published is not None:
        return within_limit("graphics card", gpu, published)

    radiator = specs["cooler.radiator_thickness_mm"]
    # Unless the maker says its GPU figure already counts front fans, take them off too.
    fans_counted = specs["case.max_gpu_length_includes_front_fans"] is True
    fans = 0 if fans_counted else specs["cooler.fan_thickness_mm"]
    if radiator is None or fans is None:
        return Outcome(
            Verdict.UNKNOWN,
            "The case maker gives no GPU limit with a front radiator, and the cooler's "
            "thickness isn't published, so the space left can't be estimated.",
        )

    limit = specs["case.max_gpu_length_mm"]
    space = limit - radiator - fans
    fan_math = "" if fans_counted else f" - {fans:g} mm fans"
    math = (
        f"{limit:g} mm limit - {radiator:g} mm radiator{fan_math} = {space:g} mm, "
        f"for a {gpu:g} mm graphics card"
    )
    guess = "probably won't fit" if gpu > space else "should fit"
    return Outcome(
        Verdict.WARNING,
        f"Verify in manual: the graphics card {guess} behind a front radiator, but the case "
        "maker doesn't publish a limit for this.",
        math,
    )
