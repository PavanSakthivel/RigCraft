from app.rules.engine import Outcome, check
from app.schemas.analysis import Verdict
from app.schemas.parts import FormFactor

NAMES = {
    FormFactor.ATX: "ATX",
    FormFactor.MICRO_ATX: "micro-ATX",
    FormFactor.MINI_ITX: "Mini-ITX",
}


@check(
    id="board-form-factor",
    title="Motherboard size",
    needs=["motherboard.form_factor", "case.supported_form_factors"],
)
def board_form_factor(specs):
    board, supported = specs["motherboard.form_factor"], specs["case.supported_form_factors"]
    if board not in supported:
        names = ", ".join(NAMES[size] for size in supported)
        return Outcome(
            Verdict.ERROR, f"The board is {NAMES[board]}, but the case only takes {names}."
        )
    return Outcome(Verdict.PASS, f"The case takes {NAMES[board]} boards.")
