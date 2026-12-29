"""Workload tier-balance guide: tiers and memory sizes against a target workload.

Tiers follow docs/performance-tiers.md. The minimums below are RigCraft's rough rule of
thumb (docs/workload-guide.md), not benchmark results: no percentages, no frame rates.
"""

from dataclasses import dataclass

from app.advisor.sizing import one
from app.rules.engine import Build
from app.schemas.advisor import GuideLine, WorkloadGuide
from app.schemas.analysis import Verdict
from app.schemas.builds import Workload
from app.schemas.parts import Category


@dataclass(frozen=True)
class Minimums:
    cpu_tier: int
    gpu_tier: int
    ram_gb: int
    vram_gb: int


# RigCraft's rough rule of thumb. Pavan to confirm; keep docs/workload-guide.md in step.
WORKLOAD_MINIMUMS = {
    Workload.GAMING_1080P: Minimums(cpu_tier=2, gpu_tier=2, ram_gb=16, vram_gb=8),
    Workload.GAMING_1440P: Minimums(cpu_tier=2, gpu_tier=3, ram_gb=16, vram_gb=12),
    Workload.GAMING_4K: Minimums(cpu_tier=3, gpu_tier=4, ram_gb=32, vram_gb=16),
    Workload.CREATION: Minimums(cpu_tier=3, gpu_tier=2, ram_gb=32, vram_gb=8),
    Workload.LOCAL_AI: Minimums(cpu_tier=2, gpu_tier=3, ram_gb=32, vram_gb=16),
}

# A gap this big between CPU and GPU tiers gets a note that one may hold the other back.
UNBALANCED_TIER_GAP = 2

NAMES = {
    Workload.GAMING_1080P: "1080p gaming",
    Workload.GAMING_1440P: "1440p gaming",
    Workload.GAMING_4K: "4K gaming",
    Workload.CREATION: "3D and video creation",
    Workload.LOCAL_AI: "local AI",
}


def workload_guide(build: Build, workload: Workload | None) -> WorkloadGuide:
    if workload is None:
        return WorkloadGuide(workload=None, message="Choose what the PC is mainly for.")

    minimums = WORKLOAD_MINIMUMS[workload]
    cpu, gpu, ram = (one(build, c) for c in (Category.CPU, Category.GPU, Category.RAM))
    lines = [
        line("CPU tier", cpu and cpu.specs.performance_tier, minimums.cpu_tier, "CPU", ""),
        line(
            "GPU tier", gpu and gpu.specs.performance_tier, minimums.gpu_tier, "graphics card", ""
        ),
        line("RAM", ram and ram.specs.capacity_gb, minimums.ram_gb, "RAM kit", " GB"),
        line("VRAM", gpu and gpu.specs.vram_gb, minimums.vram_gb, "graphics card", " GB"),
    ]

    balance = None
    if cpu and gpu:
        gap = gpu.specs.performance_tier - cpu.specs.performance_tier
        if gap >= UNBALANCED_TIER_GAP:
            balance = "The CPU is well below the graphics card's tier and may hold it back."
        elif -gap >= UNBALANCED_TIER_GAP:
            balance = "The graphics card is well below the CPU's tier; it will set the limit."
    return WorkloadGuide(workload=NAMES[workload], lines=lines, balance=balance)


def line(what: str, have: int | None, minimum: int, part_name: str, unit: str) -> GuideLine:
    if have is None:
        return GuideLine(
            what=what,
            have=None,
            rough_minimum=minimum,
            verdict=Verdict.UNKNOWN,
            message=f"Choose a {part_name}.",
        )
    ok = have >= minimum
    return GuideLine(
        what=what,
        have=have,
        rough_minimum=minimum,
        verdict=Verdict.PASS if ok else Verdict.WARNING,
        message=f"{have}{unit}, {'at or above' if ok else 'below'} the rough minimum "
        f"of {minimum}{unit}.",
    )
