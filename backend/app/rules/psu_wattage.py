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

from app.rules.engine import Outcome, check
from app.schemas.analysis import Verdict
from app.schemas.parts import AtxVersion

REST_OF_PC_W = (60, 80)

# How much bigger than the steady load the PSU should be. RigCraft's own rule of thumb,
# not a published limit: ATX 3.x units are designed to absorb GPU spikes, so they need less.
HEADROOM = {AtxVersion.V2: 1.35, AtxVersion.V3_0: 1.2, AtxVersion.V3_1: 1.2}

# CPU peak power as a multiple of TDP, used only when peak power isn't published.
UNPUBLISHED_PEAK_FACTOR = 1.35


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
    turbo, tdp = specs["cpu.max_turbo_power_w"], specs["cpu.tdp_w"]
    gpu, psu = specs["gpu.tbp_w"], specs["psu.wattage_w"]
    recommended = specs["gpu.recommended_psu_w"]

    if turbo is None:
        cpu_low, cpu_high = tdp, round(tdp * UNPUBLISHED_PEAK_FACTOR)
        cpu_math = (
            f"{cpu_low}-{cpu_high} W CPU (estimated from {tdp} W TDP; peak power not published)"
        )
    else:
        cpu_low = cpu_high = turbo
        cpu_math = f"{turbo} W CPU"
    low = cpu_low + gpu + REST_OF_PC_W[0]
    high = cpu_high + gpu + REST_OF_PC_W[1]
    headroom = HEADROOM[specs["psu.atx_version"]]
    wanted = round(high * headroom)
    # Without a published CPU ceiling, the GPU maker's recommendation is the safer floor.
    target = wanted if turbo is not None else max(wanted, recommended)

    math = (
        f"{cpu_math} + {gpu} W GPU + {REST_OF_PC_W[0]}-{REST_OF_PC_W[1]} W for the rest "
        f"= {low}-{high} W steady; x {headroom:g} headroom = {wanted} W. "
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
