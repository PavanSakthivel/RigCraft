from app.rules.engine import check
from app.rules.limits import within_limit
from app.schemas.parts import CoolerType


@check(
    id="cooler-height",
    title="CPU cooler height",
    needs=["cooler.height_mm", "case.max_cooler_height_mm"],
    applies_if={"cooler.cooler_type": CoolerType.AIR},
)
def cooler_height(specs):
    return within_limit("CPU cooler", specs["cooler.height_mm"], specs["case.max_cooler_height_mm"])
