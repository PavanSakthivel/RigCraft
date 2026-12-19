"""PSU wattage against the estimated steady load of the whole PC.

CPU and GPU power are published; the board, RAM, storage and fans are estimated at
60-80 W together. It is an Error only if the PSU can't cover even the low end.
Above that, too little room for short GPU power spikes is a Warning.
"""

from app.rules.engine import Outcome, check
from app.schemas.analysis import Verdict
from app.schemas.parts import AtxVersion

REST_OF_PC_W = (60, 80)

# How much bigger than the steady load the PSU should be. RigCraft's own rule of thumb,
# not a published limit: ATX 3.x units are designed to absorb GPU spikes, so they need less.
HEADROOM = {AtxVersion.V2: 1.35, AtxVersion.V3_0: 1.2, AtxVersion.V3_1: 1.2}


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
    cpu = specs["cpu.tdp_w"] if turbo is None else turbo
    cpu_label = "CPU (TDP, no turbo figure published)" if turbo is None else "CPU"
    gpu, psu = specs["gpu.tbp_w"], specs["psu.wattage_w"]
    low, high = (cpu + gpu + rest for rest in REST_OF_PC_W)
    headroom = HEADROOM[specs["psu.atx_version"]]
    wanted = round(high * headroom)

    math = (
        f"{cpu} W {cpu_label} + {gpu} W GPU + {REST_OF_PC_W[0]}-{REST_OF_PC_W[1]} W for the rest "
        f"= {low}-{high} W steady; x {headroom:g} headroom = {wanted} W. "
        f"The GPU maker recommends {specs['gpu.recommended_psu_w']} W."
    )
    if psu < low:
        return Outcome(
            Verdict.ERROR, f"A {psu} W PSU is below the estimated steady load of {low} W.", math
        )
    if psu < wanted:
        return Outcome(
            Verdict.WARNING,
            f"A {psu} W PSU leaves little room for short GPU power spikes; "
            f"about {wanted} W would be safer.",
            math,
        )
    return Outcome(Verdict.PASS, f"A {psu} W PSU covers the estimated load with headroom.", math)
