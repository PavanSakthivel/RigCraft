from app.rules.engine import check
from app.rules.limits import within_limit


@check(id="psu-length", title="PSU length", needs=["psu.length_mm", "case.max_psu_length_mm"])
def psu_length(specs):
    return within_limit("power supply", specs["psu.length_mm"], specs["case.max_psu_length_mm"])
