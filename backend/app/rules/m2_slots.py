from app.rules.engine import Outcome, check
from app.schemas.analysis import Verdict
from app.schemas.parts import StorageFormFactor


def m2_drives(form_factors: list[StorageFormFactor]) -> int:
    return sum(f is StorageFormFactor.M2_2280 for f in form_factors)


@check(
    id="m2-slots",
    title="M.2 slots",
    needs=["storage.form_factor", "motherboard.m2_slots"],
)
def m2_slots(specs):
    drives, slots = m2_drives(specs["storage.form_factor"]), specs["motherboard.m2_slots"]
    math = f"{drives} M.2 drives vs {slots} M.2 slots"
    if drives > slots:
        return Outcome(
            Verdict.ERROR,
            f"The build has {drives} M.2 drives, but the board has {slots} slots.",
            math,
        )
    return Outcome(Verdict.PASS, "The board has an M.2 slot for every M.2 drive.", math)
