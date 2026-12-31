from app.rules.engine import Outcome, check
from app.schemas.analysis import Verdict
from app.schemas.parts import CoolerType


@check(
    id="ram-height",
    title="RAM height under the cooler",
    needs=["ram.module_height_mm", "cooler.ram_clearance_mm"],
    applies_if={"cooler.cooler_type": CoolerType.AIR},
)
def ram_height(specs):
    height, clearance = specs["ram.module_height_mm"], specs["cooler.ram_clearance_mm"]
    math = f"{height:g} mm RAM vs {clearance:g} mm clearance under the cooler"
    if height > clearance:
        return Outcome(
            Verdict.ERROR,
            f"The RAM is {height - clearance:g} mm too tall to fit under the cooler.",
            math,
        )
    return Outcome(Verdict.PASS, "The RAM fits under the cooler.", math)
