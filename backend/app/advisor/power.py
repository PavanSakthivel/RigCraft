"""Power estimates shared by the PSU check and the setup advisor.

Every number here is either a published spec or one of the rule-of-thumb constants
below, and each result carries the sum that produced it.
"""

import math
from dataclasses import dataclass

from app.schemas.parts import AtxVersion

# Board, RAM, storage and fans together. RigCraft's estimate, not a published figure.
REST_OF_PC_W = (60, 80)

# How much bigger than the steady load the PSU should be. RigCraft's own rule of thumb,
# not a published limit: ATX 3.x units are designed to absorb GPU spikes, so they need less.
HEADROOM = {AtxVersion.V2: 1.35, AtxVersion.V3_0: 1.2, AtxVersion.V3_1: 1.2}

# CPU peak power as a multiple of TDP, used only when peak power isn't published
# (AMD's stock AM4/AM5 package power is about 1.35 x TDP: 65 W -> 88 W, 105 W -> 142 W).
UNPUBLISHED_PEAK_FACTOR = 1.35

# PSUs are sold in 50 W steps, so suggestions are rounded up to the next one.
PSU_STEP_W = 50

# Typical of budget UPS units; the user can change it.
DEFAULT_UPS_POWER_FACTOR = 0.6
# Extra room so the UPS isn't run at its limit; RigCraft's rule of thumb, adjustable.
DEFAULT_UPS_RUNTIME_MARGIN = 1.25


@dataclass(frozen=True)
class LoadEstimate:
    low_w: int  # published figures only: the Error line
    high_w: int  # includes the CPU peak estimate when peak power isn't published
    peak_published: bool
    sum_text: str  # "65-88 W CPU (...) + 180 W GPU + 60-80 W for the rest = 305-348 W"


def estimate_load(tdp_w: int, max_turbo_power_w: int | None, gpu_tbp_w: int) -> LoadEstimate:
    if max_turbo_power_w is None:
        cpu_low, cpu_high = tdp_w, round(tdp_w * UNPUBLISHED_PEAK_FACTOR)
        cpu_text = (
            f"{cpu_low}-{cpu_high} W CPU (estimated from {tdp_w} W TDP; peak power not published)"
        )
    else:
        cpu_low = cpu_high = max_turbo_power_w
        cpu_text = f"{max_turbo_power_w} W CPU"
    low = cpu_low + gpu_tbp_w + REST_OF_PC_W[0]
    high = cpu_high + gpu_tbp_w + REST_OF_PC_W[1]
    text = (
        f"{cpu_text} + {gpu_tbp_w} W GPU + {REST_OF_PC_W[0]}-{REST_OF_PC_W[1]} W for the rest "
        f"= {low}-{high} W"
    )
    return LoadEstimate(low, high, max_turbo_power_w is not None, text)


def round_up(value: float, step: int) -> int:
    return math.ceil(value / step) * step
