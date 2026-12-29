"""PSU and UPS sizing for a build.

UPS formula from the plan: VA_min = (P_steady + P_monitor) / PF_UPS x runtime margin.
"""

import math
from decimal import Decimal

from app.advisor.power import (
    DEFAULT_UPS_POWER_FACTOR,
    DEFAULT_UPS_RUNTIME_MARGIN,
    HEADROOM,
    PSU_STEP_W,
    estimate_load,
    round_up,
)
from app.rules.engine import Build
from app.schemas.advisor import PowerAdvice, UpsAdvice
from app.schemas.analysis import Verdict
from app.schemas.parts import AtxVersion, Category, GpuPowerConnector


def one(build: Build, category: Category):
    parts = build.parts_in(category)
    return parts[0] if parts else None


def size_psu(build: Build) -> PowerAdvice:
    cpu, gpu = one(build, Category.CPU), one(build, Category.GPU)
    missing = [c for c, p in ((Category.CPU, cpu), (Category.GPU, gpu)) if p is None]
    if missing:
        return PowerAdvice(
            verdict=Verdict.UNKNOWN,
            message="Choose a CPU and a graphics card to size the PSU.",
            missing_parts=missing,
        )

    load = estimate_load(cpu.specs.tdp_w, cpu.specs.max_turbo_power_w, gpu.specs.tbp_w)
    recommended = gpu.specs.recommended_psu_w
    floor = 0 if load.peak_published else recommended

    def suggest(version: AtxVersion) -> tuple[int, str]:
        wanted = load.high_w * HEADROOM[version]
        size = round_up(max(wanted, floor), PSU_STEP_W)
        return size, f"{load.high_w} W x {HEADROOM[version]:g} = {wanted:g} W"

    atx3, atx3_text = suggest(AtxVersion.V3_1)
    atx2, atx2_text = suggest(AtxVersion.V2)
    floor_text = (
        ""
        if load.peak_published
        else f"; at least the GPU maker's {recommended} W, as the CPU's peak power isn't published"
    )
    method = (
        f"{load.sum_text} steady. ATX 3.x: {atx3_text}; ATX 2.x: {atx2_text}{floor_text}; "
        f"rounded up to the next {PSU_STEP_W} W."
    )

    notes = []
    psu = one(build, Category.PSU)
    needs_12v2x6 = gpu.specs.power_connector_type is GpuPowerConnector.TWELVE_V_2X6
    if needs_12v2x6 and psu is None:
        notes.append(
            "The graphics card uses a 12V-2x6 connector; choose an ATX 3.0/3.1 PSU with a "
            "native 12V-2x6 cable to avoid using an adapter."
        )
    elif psu is not None and needs_12v2x6 and not psu.specs.has_native_12v2x6:
        notes.append(
            "The graphics card uses a 12V-2x6 connector and this PSU has no native cable, "
            "so it needs an adapter: seat it fully and don't bend the cable near the plug."
        )

    return PowerAdvice(
        verdict=Verdict.PASS,
        message=f"An ATX 3.x PSU of {atx3} W or more, or an ATX 2.x PSU of {atx2} W or more.",
        method=method,
        steady_low_w=load.low_w,
        steady_high_w=load.high_w,
        suggested_psu_w_atx3=atx3,
        suggested_psu_w_atx2=atx2,
        gpu_recommended_psu_w=recommended,
        notes=notes,
    )


def size_ups(
    power: PowerAdvice,
    monitor_w: int | None,
    power_factor: float = DEFAULT_UPS_POWER_FACTOR,
    runtime_margin: float = DEFAULT_UPS_RUNTIME_MARGIN,
) -> UpsAdvice:
    settings = {"power_factor": power_factor, "runtime_margin": runtime_margin}
    if power.steady_high_w is None:
        return UpsAdvice(
            verdict=Verdict.UNKNOWN,
            message="Choose a CPU and a graphics card first; the UPS is sized from them.",
            missing_parts=power.missing_parts,
            **settings,
        )
    if monitor_w is None:
        return UpsAdvice(
            verdict=Verdict.UNKNOWN,
            message="Enter your monitor's power in watts; it's on its label or spec sheet.",
            missing_inputs=["monitor_w"],
            **settings,
        )

    load = power.steady_high_w + monitor_w
    load_d = Decimal(load)
    pf_d = Decimal(str(power_factor))
    margin_d = Decimal(str(runtime_margin))
    min_va = math.ceil(load_d / pf_d * margin_d)
    min_w = math.ceil(load_d * margin_d)
    return UpsAdvice(
        verdict=Verdict.PASS,
        message=f"A pure sine wave UPS rated at least {min_va} VA and {min_w} W.",
        method=(
            f"({power.steady_high_w} W PC + {monitor_w} W monitor) / {power_factor:g} power factor "
            f"x {runtime_margin:g} margin = {min_va} VA; {load} W x {runtime_margin:g} = {min_w} W."
        ),
        load_w=load,
        min_va=min_va,
        min_w=min_w,
        **settings,
    )
