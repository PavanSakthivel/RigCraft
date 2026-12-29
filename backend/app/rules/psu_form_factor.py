from app.rules.engine import Outcome, check
from app.schemas.analysis import Verdict

NAMES = {"atx": "ATX", "sfx": "SFX", "sfx_l": "SFX-L"}


@check(
    id="psu-form-factor",
    title="PSU size standard",
    needs=["psu.form_factor", "case.supported_psu_form_factors"],
)
def psu_form_factor(specs):
    psu, supported = specs["psu.form_factor"], specs["case.supported_psu_form_factors"]
    listed = ", ".join(NAMES[f] for f in supported)
    if psu not in supported:
        return Outcome(
            Verdict.ERROR, f"The case takes {listed} power supplies; this one is {NAMES[psu]}."
        )
    return Outcome(Verdict.PASS, f"The case takes {NAMES[psu]} power supplies.")
