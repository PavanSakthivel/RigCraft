from app.rules.engine import Outcome, check
from app.schemas.analysis import Verdict


@check(
    id="ram-slots",
    title="RAM slots",
    needs=["ram.modules_count", "motherboard.ram_slots"],
)
def ram_slots(specs):
    sticks, slots = specs["ram.modules_count"], specs["motherboard.ram_slots"]
    math = f"{sticks} sticks vs {slots} slots"
    if sticks > slots:
        return Outcome(
            Verdict.ERROR, f"The kit has {sticks} sticks, but the board has {slots} slots.", math
        )
    return Outcome(Verdict.PASS, "The board has a slot for every stick in the kit.", math)
