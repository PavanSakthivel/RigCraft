"""PSU wattage against the estimated steady load of the whole PC.

CPU and GPU power are published; the board, RAM, storage and fans are estimated at
60-80 W together. It is an Error only if the PSU can't cover even the low end, which
uses published figures alone. Above that, too little room for short GPU power spikes
is a Warning.

When the CPU maker doesn't publish peak power (AMD rarely lists PPT), the CPU can draw
more than its TDP, so two things get more cautious, and only for the Warning:
- the high end of the estimate uses TDP x 1.35 (AMD's stock PPT is about that:
  65 W -> 88 W, 105 W -> 142 W, 170 W -> 230 W);
- a Pass also needs the GPU maker's recommended PSU wattage.
"""

from app.advisor.power import HEADROOM, estimate_load
from app.rules.engine import Outcome, check
from app.schemas.analysis import Verdict


@check(
    id="psu-wattage",
    title="PSU wattage",
    needs=[
        "cpu.tdp_w",
        "gpu.tbp_w",
        "gpu.recommended_psu_w",
        "psu.wattage_w",
        "psu.atx_version",
    ],
    optional=["cpu.max_turbo_power_w"],
)
def psu_wattage(specs):
    turbo = specs["cpu.max_turbo_power_w"]
    psu, recommended = specs["psu.wattage_w"], specs["gpu.recommended_psu_w"]
    load = estimate_load(specs["cpu.tdp_w"], turbo, specs["gpu.tbp_w"])
    low, high = load.low_w, load.high_w
    headroom = HEADROOM[specs["psu.atx_version"]]
    wanted = round(high * headroom)
    # Without a published CPU ceiling, the GPU maker's recommendation is the safer floor.
    target = wanted if load.peak_published else max(wanted, recommended)

    math = (
        f"{load.sum_text} steady; x {headroom:g} headroom = {wanted} W. "
        f"The GPU maker recommends {recommended} W."
    )
    if psu < low:
        return Outcome(
            Verdict.ERROR, f"A {psu} W PSU is below the estimated steady load of {low} W.", math
        )
    if psu < wanted:
        return Outcome(
            Verdict.WARNING,
            f"A {psu} W PSU leaves little room for short GPU power spikes; "
            f"about {target} W would be safer.",
            math,
        )
    if psu < target:
        return Outcome(
            Verdict.WARNING,
            f"A {psu} W PSU covers the estimate, but the CPU's peak power isn't published "
            f"and the GPU maker recommends {recommended} W.",
            math,
        )
    return Outcome(Verdict.PASS, f"A {psu} W PSU covers the estimated load with headroom.", math)
