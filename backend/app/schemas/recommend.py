"""The "Help me choose" questionnaire and what the recommender sends back.

Answers are about use and taste, never money: RigCraft has no prices yet, and the
recommender never shows percentages, frame rates or prices.
"""

from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.analysis import BuildReport, RadiatorPosition
from app.schemas.builds import Workload
from app.schemas.parts import Category, SpecStatus


class UseCase(StrEnum):
    """The workloads the advisor knows, plus everyday and office use."""

    EVERYDAY = "everyday"  # browsing, office work, video calls, streaming video
    GAMING_1080P = "gaming_1080p"
    GAMING_1440P = "gaming_1440p"
    GAMING_4K = "gaming_4k"
    CREATION = "creation"
    LOCAL_AI = "local_ai"


class Level(StrEnum):
    """How much performance the user wants, in place of a budget."""

    ENTRY = "entry"
    MID = "mid"
    HIGH = "high"


class CpuBrand(StrEnum):
    ANY = "any"
    AMD = "amd"
    INTEL = "intel"


class GpuBrand(StrEnum):
    """The graphics chip maker, whatever brand is on the card."""

    ANY = "any"
    NVIDIA = "nvidia"
    AMD = "amd"
    INTEL = "intel"


class CaseSize(StrEnum):
    ANY = "any"
    MID_TOWER = "mid_tower"  # takes a full ATX board
    COMPACT = "compact"  # Micro-ATX at most
    SMALL = "small"  # Mini-ITX only


class Cooling(StrEnum):
    ANY = "any"
    STOCK = "stock"  # the cooler that comes in the CPU's box
    AIR = "air"
    LIQUID = "liquid"  # an all-in-one liquid cooler


class RecommendIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    use_case: UseCase
    level: Level
    cpu_brand: CpuBrand = CpuBrand.ANY
    gpu_brand: GpuBrand = GpuBrand.ANY
    case_size: CaseSize = CaseSize.ANY
    cooling: Cooling = Cooling.ANY
    storage_gb: int = Field(default=1000, ge=250, le=8000)  # smallest total wanted


class Pick(BaseModel):
    """One chosen part and why."""

    category: Category
    slug: str
    name: str
    spec_status: SpecStatus
    reason: str


class Recommendation(BaseModel):
    found: bool
    message: str
    part_slugs: list[str] = []
    stock_cooler: bool = False
    radiator_position: RadiatorPosition | None = None
    workload: Workload | None = None  # what the builder's workload guide should use
    picks: list[Pick] = []
    # Preferences the catalog couldn't meet, said plainly, and what was done instead.
    unmet: list[str] = []
    notes: list[str] = []
    report: BuildReport | None = None
