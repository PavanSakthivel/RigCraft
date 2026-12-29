"""The "Help me choose" recommender: a whole build from the catalog, from a questionnaire.

It is deterministic and uses nothing but the parts in the catalog and the real checks:

1. Each answer becomes a filter (CPU brand, graphics chip maker, case size, cooler type)
   and each use case and level a target tier, using docs/performance-tiers.md and the
   workload guide's rough minimums.
2. Parts are chosen one category at a time. Every candidate is tried against the parts
   already chosen with the real compatibility checks: any Error rules it out, and among
   the rest the one that adds the fewest Warnings and Unknowns wins, then the one that
   best matches the targets. If a later category has nothing that works, it steps back.
3. If no build fits every answer, answers are dropped one at a time (cooling, then case
   size, then graphics brand, then CPU brand) and the result says which one couldn't be
   met and what was picked instead.

There are no prices, percentages or frame rates anywhere in it.
"""

from collections.abc import Callable, Iterable
from dataclasses import dataclass, field

from app.advisor.workload import NAMES as WORKLOAD_NAMES
from app.advisor.workload import WORKLOAD_MINIMUMS, Minimums
from app.rules import CHECKS
from app.rules.engine import Build, run_checks
from app.schemas.analysis import RadiatorPosition, Verdict
from app.schemas.builds import Workload
from app.schemas.parts import (
    Category,
    CoolerType,
    FormFactor,
    GpuPowerConnector,
    MemoryType,
    PartRecord,
    SpecStatus,
)
from app.schemas.recommend import (
    CaseSize,
    Cooling,
    CpuBrand,
    GpuBrand,
    Level,
    Pick,
    Recommendation,
    RecommendIn,
    UseCase,
)

# Everyday and office use: RigCraft's rough rule of thumb, like WORKLOAD_MINIMUMS.
EVERYDAY_MINIMUMS = Minimums(cpu_tier=1, gpu_tier=1, ram_gb=16, vram_gb=0)

# The tiers each level aims for (CPU, GPU), never below the use case's rough minimum.
# RigCraft's own mapping onto docs/performance-tiers.md. Pavan to confirm.
LEVEL_TIERS = {Level.ENTRY: (1, 1), Level.MID: (2, 3), Level.HIGH: (3, 4)}
# A high-end build gets at least this much memory, whatever the use case's minimum.
HIGH_LEVEL_RAM_GB = 32

USE_NAMES = {UseCase.EVERYDAY: "everyday and office use"} | {
    UseCase(w.value): name for w, name in WORKLOAD_NAMES.items()
}
LEVEL_NAMES = {Level.ENTRY: "entry-level", Level.MID: "mid-range", Level.HIGH: "high-end"}
MAKER_NAMES = {"amd": "AMD", "intel": "Intel", "nvidia": "NVIDIA"}
CASE_NAMES = {
    CaseSize.MID_TOWER: "mid-tower (full ATX)",
    CaseSize.COMPACT: "compact (Micro-ATX)",
    CaseSize.SMALL: "small (Mini-ITX)",
}
BOARD_NAMES = {
    FormFactor.ATX: "ATX",
    FormFactor.MICRO_ATX: "Micro-ATX",
    FormFactor.MINI_ITX: "Mini-ITX",
}
DRIVE_NAMES = {"nvme": "NVMe", "sata": "SATA"}
COOLING_NAMES = {
    Cooling.STOCK: "the stock cooler from the CPU box",
    Cooling.AIR: "an air cooler",
    Cooling.LIQUID: "a liquid cooler",
}

BOARD_SIZES = [FormFactor.ATX, FormFactor.MICRO_ATX, FormFactor.MINI_ITX]  # largest first

# The order parts are chosen in: each one is checked against those before it.
ORDER = [
    Category.CPU,
    Category.CASE,
    Category.MOTHERBOARD,
    Category.COOLER,
    Category.GPU,
    Category.RAM,
    Category.PSU,
    Category.STORAGE,
]
# Answers are dropped in this order when no build meets them all.
RELAX_ORDER = ["cooling", "case_size", "gpu_brand", "cpu_brand"]
# A safety limit on how many part combinations one search may try.
MAX_STEPS = 20_000


@dataclass(frozen=True)
class Targets:
    use: UseCase
    level: Level
    cpu_tier: int
    gpu_tier: int
    ram_gb: int
    vram_gb: int
    storage_gb: int
    raised: bool  # the use case's minimum is above what the level alone asks for


@dataclass(frozen=True)
class Option:
    """One choice for one category: a part, or the CPU's stock cooler, plus a radiator spot."""

    part: PartRecord | None
    stock_cooler: bool = False
    radiator_position: RadiatorPosition | None = None


@dataclass
class Search:
    targets: Targets
    candidates: dict[Category, Callable[[dict[Category, Option]], list[Option]]]
    steps: int = 0
    chosen: dict[Category, Option] = field(default_factory=dict)


def targets_for(answers: RecommendIn) -> Targets:
    if answers.use_case is UseCase.EVERYDAY:
        minimums = EVERYDAY_MINIMUMS
    else:
        minimums = WORKLOAD_MINIMUMS[Workload(answers.use_case.value)]
    cpu_level, gpu_level = LEVEL_TIERS[answers.level]
    ram = minimums.ram_gb
    if answers.level is Level.HIGH:
        ram = max(ram, HIGH_LEVEL_RAM_GB)
    return Targets(
        use=answers.use_case,
        level=answers.level,
        cpu_tier=max(cpu_level, minimums.cpu_tier),
        gpu_tier=max(gpu_level, minimums.gpu_tier),
        ram_gb=ram,
        vram_gb=minimums.vram_gb,
        storage_gb=answers.storage_gb,
        raised=minimums.cpu_tier > cpu_level or minimums.gpu_tier > gpu_level,
    )


def build_of(chosen: dict[Category, Option]) -> Build:
    parts = [o.part for o in chosen.values() if o.part is not None]
    cooler = chosen.get(Category.COOLER)
    return Build(
        parts,
        radiator_position=cooler.radiator_position if cooler else None,
        stock_cooler=bool(cooler and cooler.stock_cooler),
    )


def problems(chosen: dict[Category, Option]) -> tuple[bool, int]:
    """(any Error, how many Warnings and Unknowns among checks that have all they need)."""
    report = run_checks(build_of(chosen), CHECKS)
    error = any(r.verdict is Verdict.ERROR for r in report.results)
    issues = sum(
        r.verdict in (Verdict.WARNING, Verdict.UNKNOWN)
        and not r.missing_parts
        and not r.missing_choices
        for r in report.results
    )
    return error, issues


def search(state: Search, depth: int = 0) -> bool:
    """Depth-first over ORDER: the first build with no Error, best options tried first."""
    if depth == len(ORDER):
        return True
    category = ORDER[depth]
    scored = []
    for rank, option in enumerate(state.candidates[category](state.chosen)):
        state.steps += 1
        if state.steps > MAX_STEPS:
            return False
        trial = state.chosen | {category: option}
        error, issues = problems(trial)
        if not error:
            scored.append((issues, rank, option))
    for _, _, option in sorted(scored, key=lambda s: (s[0], s[1])):
        state.chosen[category] = option
        if search(state, depth + 1):
            return True
        del state.chosen[category]
    return False


def tier_key(tier: int, target: int) -> tuple[bool, int]:
    """At or above the target first, then the closest."""
    return (tier < target, abs(tier - target))


def candidate_lists(
    catalog: list[PartRecord], answers: RecommendIn, targets: Targets, relaxed: set[str]
) -> dict[Category, Callable[[dict[Category, Option]], list[Option]]]:
    by_category: dict[Category, list[PartRecord]] = {c: [] for c in Category}
    for part in sorted(catalog, key=lambda p: p.slug):
        by_category[part.category].append(part)

    cpu_brand = CpuBrand.ANY if "cpu_brand" in relaxed else answers.cpu_brand
    gpu_brand = GpuBrand.ANY if "gpu_brand" in relaxed else answers.gpu_brand
    case_size = CaseSize.ANY if "case_size" in relaxed else answers.case_size
    cooling = Cooling.ANY if "cooling" in relaxed else answers.cooling

    def cpus(_: dict) -> list[Option]:
        parts = [
            p
            for p in by_category[Category.CPU]
            if cpu_brand is CpuBrand.ANY or p.brand.lower() == cpu_brand.value
        ]
        if cooling is Cooling.STOCK:
            parts = [p for p in parts if p.specs.cooler_included is True]
        # Within a tier: mid and high builds try current platforms first (CPUs that take
        # DDR5); entry builds try the older DDR4 platforms first, which cost less to build on.
        wants_ddr5 = targets.level is not Level.ENTRY

        def current_platform_last(p: PartRecord) -> bool:
            takes_ddr5 = MemoryType.DDR5 in p.specs.memory_types_supported
            return takes_ddr5 is not wants_ddr5

        parts.sort(
            key=lambda p: (
                *tier_key(p.specs.performance_tier, targets.cpu_tier),
                current_platform_last(p),
                p.specs.tdp_w,
            )
        )
        return [Option(p) for p in parts]

    def cases(_: dict) -> list[Option]:
        def fits(p: PartRecord) -> bool:
            boards = set(p.specs.supported_form_factors)
            if case_size is CaseSize.MID_TOWER:
                return FormFactor.ATX in boards
            if case_size is CaseSize.COMPACT:
                return FormFactor.MICRO_ATX in boards and FormFactor.ATX not in boards
            if case_size is CaseSize.SMALL:
                return boards == {FormFactor.MINI_ITX}
            return True

        parts = [p for p in by_category[Category.CASE] if fits(p)]
        parts.sort(key=lambda p: -p.specs.max_gpu_length_mm)
        return [Option(p) for p in parts]

    def boards(chosen: dict[Category, Option]) -> list[Option]:
        case = chosen[Category.CASE].part
        largest = next(f for f in BOARD_SIZES if f in case.specs.supported_form_factors)
        parts = sorted(
            by_category[Category.MOTHERBOARD],
            # The board size the case is made for first, then more M.2 slots.
            key=lambda p: (p.specs.form_factor is not largest, -p.specs.m2_slots),
        )
        return [Option(p) for p in parts]

    def coolers(chosen: dict[Category, Option]) -> list[Option]:
        cpu = chosen[Category.CPU].part
        air = [
            Option(p) for p in by_category[Category.COOLER] if p.specs.cooler_type is CoolerType.AIR
        ]
        liquid_parts = sorted(
            (p for p in by_category[Category.COOLER] if p.specs.cooler_type is CoolerType.AIO),
            # High-end builds try the biggest radiator first; others the smallest,
            # which fits more cases.
            key=lambda p: (
                -p.specs.radiator_size_mm
                if targets.level is Level.HIGH
                else p.specs.radiator_size_mm
            ),
        )
        liquid = [
            Option(p, radiator_position=position)
            for p in liquid_parts
            for position in (RadiatorPosition.TOP, RadiatorPosition.FRONT)
        ]
        stock = [Option(None, stock_cooler=True)] if cpu and cpu.specs.cooler_included else []
        if cooling is Cooling.STOCK:
            return stock
        if cooling is Cooling.AIR:
            return air
        if cooling is Cooling.LIQUID:
            return liquid
        # No preference: air coolers first (their height is published, so it gets checked).
        return air + stock + liquid

    def gpus(_: dict) -> list[Option]:
        parts = [
            p
            for p in by_category[Category.GPU]
            if gpu_brand is GpuBrand.ANY or p.specs.gpu_maker.value == gpu_brand.value
        ]
        parts.sort(
            key=lambda p: (
                *tier_key(p.specs.performance_tier, targets.gpu_tier),
                p.specs.vram_gb < targets.vram_gb,
                p.specs.tbp_w,
            )
        )
        return [Option(p) for p in parts]

    def memory(_: dict) -> list[Option]:
        parts = sorted(
            by_category[Category.RAM],
            key=lambda p: (
                p.specs.capacity_gb < targets.ram_gb,
                p.specs.capacity_gb,
                -p.specs.speed_mts,
            ),
        )
        return [Option(p) for p in parts]

    def psus(chosen: dict[Category, Option]) -> list[Option]:
        gpu = chosen[Category.GPU].part
        wants_12v2x6 = (
            gpu is not None and gpu.specs.power_connector_type is GpuPowerConnector.TWELVE_V_2X6
        )
        parts = sorted(
            by_category[Category.PSU],
            key=lambda p: (wants_12v2x6 and not p.specs.has_native_12v2x6, p.specs.wattage_w),
        )
        return [Option(p) for p in parts]

    def drives(chosen: dict[Category, Option]) -> list[Option]:
        board = chosen[Category.MOTHERBOARD].part
        nvme_ok = board is not None and board.specs.m2_slots > 0
        parts = sorted(
            by_category[Category.STORAGE],
            key=lambda p: (
                p.specs.capacity_gb < targets.storage_gb,
                not (nvme_ok and p.specs.interface.value == "nvme"),
                p.specs.capacity_gb,
                -(p.specs.pcie_gen or 0),
            ),
        )
        return [Option(p) for p in parts]

    return {
        Category.CPU: cpus,
        Category.CASE: cases,
        Category.MOTHERBOARD: boards,
        Category.COOLER: coolers,
        Category.GPU: gpus,
        Category.RAM: memory,
        Category.PSU: psus,
        Category.STORAGE: drives,
    }


def recommend(catalog: Iterable[PartRecord], answers: RecommendIn) -> Recommendation:
    catalog = list(catalog)
    targets = targets_for(answers)
    asked = {
        "cooling": answers.cooling is not Cooling.ANY,
        "case_size": answers.case_size is not CaseSize.ANY,
        "gpu_brand": answers.gpu_brand is not GpuBrand.ANY,
        "cpu_brand": answers.cpu_brand is not CpuBrand.ANY,
    }
    for dropped in range(len(RELAX_ORDER) + 1):
        if dropped and not asked[RELAX_ORDER[dropped - 1]]:
            continue  # dropping an answer the user didn't give changes nothing
        relaxed = set(RELAX_ORDER[:dropped])
        state = Search(targets, candidate_lists(catalog, answers, targets, relaxed))
        if search(state):
            return explain(state.chosen, answers, targets, relaxed, asked)
    return Recommendation(
        found=False,
        message=(
            "RigCraft's catalog has no combination of parts that passes every check for these "
            "answers, even after setting aside the brand, case and cooling choices. The catalog "
            "is still small; try another level or use case."
        ),
    )


def explain(
    chosen: dict[Category, Option],
    answers: RecommendIn,
    targets: Targets,
    relaxed: set[str],
    asked: dict[str, bool],
) -> Recommendation:
    build = build_of(chosen)
    report = run_checks(build, CHECKS)
    cpu = chosen[Category.CPU].part
    gpu = chosen[Category.GPU].part
    cooler_option = chosen[Category.COOLER]
    use = USE_NAMES[targets.use]
    level = LEVEL_NAMES[targets.level]

    unmet = [
        unmet_message(name, answers, chosen)
        for name in RELAX_ORDER
        if name in relaxed and asked[name]
    ]
    notes = []
    if targets.raised:
        notes.append(
            f"For {use}, RigCraft's rough guide asks for at least a tier {targets.cpu_tier} CPU "
            f"and a tier {targets.gpu_tier} graphics card, so the {level} targets were raised "
            "to that."
        )
    for part, target, what in (
        (cpu, targets.cpu_tier, "CPU"),
        (gpu, targets.gpu_tier, "graphics card"),
    ):
        if part.specs.performance_tier < target:
            notes.append(
                f"No {what} that fits these answers reaches tier {target} in RigCraft's "
                f"catalog; the {part.brand} {part.model} (tier {part.specs.performance_tier}) "
                "is the closest."
            )

    picks = []
    for category in ORDER:
        option = chosen[category]
        if option.stock_cooler:
            stock = build.parts_in(Category.COOLER)[0]
            picks.append(
                Pick(
                    category=Category.COOLER,
                    slug=stock.slug,
                    name=f"{stock.brand} {stock.model}",
                    spec_status=stock.spec_status,
                    reason=reason(category, stock, chosen, targets, answers),
                )
            )
            continue
        part = option.part
        picks.append(
            Pick(
                category=category,
                slug=part.slug,
                name=f"{part.brand} {part.model}",
                spec_status=part.spec_status,
                reason=reason(category, part, chosen, targets, answers),
            )
        )

    unverified = sum(p.spec_status is SpecStatus.UNVERIFIED for p in picks)
    if unverified:
        notes.append(
            f"{unverified} of these parts have specs no one has checked against the maker's "
            "page yet; they're marked unverified."
        )
    counts = report.counts
    left = [
        plural(counts[v], word)
        for v, word in ((Verdict.WARNING, "warning"), (Verdict.UNKNOWN, "unknown"))
        if counts[v]
    ]
    message = f"{an(level).capitalize()} build for {use}, chosen from RigCraft's catalog. " + (
        f"The checks find no errors; {' and '.join(left)} to look at in the builder."
        if left
        else "Every check passes."
    )
    return Recommendation(
        found=True,
        message=message,
        part_slugs=[chosen[c].part.slug for c in ORDER if chosen[c].part is not None],
        stock_cooler=cooler_option.stock_cooler,
        radiator_position=cooler_option.radiator_position,
        workload=None if targets.use is UseCase.EVERYDAY else Workload(targets.use.value),
        picks=picks,
        unmet=unmet,
        notes=notes,
        report=report,
    )


def an(word: str) -> str:
    """ "an AMD", "an Intel", "an NVIDIA": the maker names all start with a vowel sound."""
    return f"{'an' if word[0] in 'AEIOUaeiou' or word in ('NVIDIA',) else 'a'} {word}"


def plural(count: int, word: str) -> str:
    return f"{count} {word}{'' if count == 1 else 's'}"


def unmet_message(name: str, answers: RecommendIn, chosen: dict[Category, Option]) -> str:
    cpu, gpu, case = (chosen[c].part for c in (Category.CPU, Category.GPU, Category.CASE))
    cooler = chosen[Category.COOLER]
    if name == "cooling":
        if cooler.stock_cooler:
            got = "the CPU's stock cooler"
        elif cooler.part.specs.cooler_type is CoolerType.AIO:
            got = "a liquid cooler"
        else:
            got = "an air cooler"
        return (
            f"You asked for {COOLING_NAMES[answers.cooling]}, but no build in the catalog works "
            f"with that and your other answers, so this one uses {got}."
        )
    if name == "case_size":
        return (
            f"You asked for a {CASE_NAMES[answers.case_size]} case, but none in the catalog works "
            f"with your other answers, so this build uses the {case.brand} {case.model}."
        )
    if name == "gpu_brand":
        return (
            f"You asked for {an(MAKER_NAMES[answers.gpu_brand.value])} graphics card, but none "
            f"in the catalog works with your other answers, so this build uses "
            f"{an(MAKER_NAMES[gpu.specs.gpu_maker.value])} card."
        )
    return (
        f"You asked for {an(MAKER_NAMES[answers.cpu_brand.value])} CPU, but none in the catalog "
        f"works with your other answers, so this build uses the {cpu.brand} {cpu.model}."
    )


def reason(
    category: Category,
    part: PartRecord,
    chosen: dict[Category, Option],
    targets: Targets,
    answers: RecommendIn,
) -> str:
    s = part.specs
    use = USE_NAMES[targets.use]
    if category is Category.CPU:
        brand = (
            f"{part.brand}, as you asked"
            if answers.cpu_brand is not CpuBrand.ANY
            and part.brand.lower() == answers.cpu_brand.value
            else part.brand
        )
        text = (
            f"Tier {s.performance_tier} CPU ({brand}) for a tier {targets.cpu_tier} target "
            f"for {use}. CPUs closest to the target are tried first, then "
            f"{'DDR4 platforms' if targets.level is Level.ENTRY else 'DDR5 platforms'}, "
            f"then lower rated power ({s.tdp_w} W here)."
        )
        if chosen[Category.COOLER].stock_cooler:
            text += f" It comes with the {s.included_cooler} in the box."
        return text
    if category is Category.CASE:
        size = (
            f"your {CASE_NAMES[answers.case_size]} choice"
            if answers.case_size is not CaseSize.ANY
            else "these parts"
        )
        return (
            f"Fits {size}. Cases with the most graphics-card room are tried first; this one "
            f"takes cards up to {s.max_gpu_length_mm:g} mm."
        )
    if category is Category.MOTHERBOARD:
        return (
            f"{s.socket} socket for the CPU and {BOARD_NAMES[s.form_factor]}, the board size "
            f"the case is made for where one fits; {s.memory_type.value.upper()} memory and "
            f"{s.m2_slots} M.2 slots (boards with more are tried first)."
        )
    if category is Category.COOLER:
        case = chosen[Category.CASE].part
        option = chosen[Category.COOLER]
        if option.stock_cooler:
            height = (
                f"{s.height_mm:g} mm tall, under the case's {case.specs.max_cooler_height_mm:g} mm"
                if s.height_mm
                else "its height isn't published, so the case fit shows as Unknown"
            )
            return f"The cooler that comes in the CPU box: {height}."
        if s.cooler_type is CoolerType.AIO:
            return (
                f"{s.radiator_size_mm} mm liquid cooler, radiator at the "
                f"{option.radiator_position.value} of the case, which takes it there."
            )
        return (
            f"Air cooler for the {chosen[Category.CPU].part.specs.socket} socket, "
            f"{s.height_mm:g} mm tall, under the case's "
            f"{case.specs.max_cooler_height_mm:g} mm limit."
        )
    if category is Category.GPU:
        maker = MAKER_NAMES[s.gpu_maker.value]
        if answers.gpu_brand is not GpuBrand.ANY and s.gpu_maker.value == answers.gpu_brand.value:
            maker += ", as you asked"
        vram = f"{s.vram_gb} GB of video memory"
        if targets.vram_gb:
            vram += f" (rough guide: {targets.vram_gb} GB)"
        return (
            f"Tier {s.performance_tier} graphics card ({maker}), against a tier "
            f"{targets.gpu_tier} target for {use}; {vram}."
        )
    if category is Category.RAM:
        text = (
            f"{s.capacity_gb} GB of {s.memory_type.value.upper()} for the board; the rough "
            f"guide for this build is {targets.ram_gb} GB, and smaller kits that meet it are "
            "tried first."
        )
        if s.capacity_gb < targets.ram_gb:
            text += " No kit in the catalog that suits the board reaches it."
        return text
    if category is Category.PSU:
        text = (
            f"{s.wattage_w} W {s.form_factor.value.upper().replace('_', '-')} power supply. "
            "Smaller ones are tried first; the power check doesn't rule this one out for "
            "these parts."
        )
        gpu = chosen[Category.GPU].part
        if gpu.specs.power_connector_type is GpuPowerConnector.TWELVE_V_2X6 and s.has_native_12v2x6:
            text += " It has the 12V-2x6 cable the graphics card uses."
        return text
    return (
        f"{s.capacity_gb} GB {DRIVE_NAMES[s.interface.value]} drive, meeting the "
        f"{targets.storage_gb} GB you asked for."
        if s.capacity_gb >= targets.storage_gb
        else f"{s.capacity_gb} GB {DRIVE_NAMES[s.interface.value]} drive: the largest in the "
        f"catalog, short of the {targets.storage_gb} GB you asked for; add a second drive "
        "in the builder."
    )
