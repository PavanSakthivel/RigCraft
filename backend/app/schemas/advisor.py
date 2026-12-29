"""What the setup advisor sends back. Every number comes with the sum that produced it."""

from pydantic import BaseModel, ConfigDict, Field

from app.advisor.power import DEFAULT_UPS_POWER_FACTOR, DEFAULT_UPS_RUNTIME_MARGIN
from app.schemas.analysis import RadiatorPosition, Verdict
from app.schemas.builds import Workload
from app.schemas.parts import Category


class Advice(BaseModel):
    model_config = ConfigDict(frozen=True)

    verdict: Verdict  # unknown when a part or an input is missing, never a guess
    message: str
    method: str | None = None  # the formula with this build's numbers in it
    missing_parts: list[Category] = []
    missing_inputs: list[str] = []


class PowerAdvice(Advice):
    steady_low_w: int | None = None
    steady_high_w: int | None = None
    suggested_psu_w_atx3: int | None = None
    suggested_psu_w_atx2: int | None = None
    gpu_recommended_psu_w: int | None = None
    notes: list[str] = []


class UpsAdvice(Advice):
    load_w: int | None = None
    min_va: int | None = None
    min_w: int | None = None
    power_factor: float
    runtime_margin: float
    waveform: str = (
        "Choose a pure sine wave UPS: PSUs with active PFC (almost all modern ones) can "
        "shut down when a stepped or simulated sine UPS switches to battery."
    )


class ChecklistItem(BaseModel):
    """One line of the airflow and radiator checklist."""

    model_config = ConfigDict(frozen=True)

    topic: str
    verdict: Verdict
    message: str
    fields_used: list[str] = []
    missing_fields: list[str] = []


class GuideLine(BaseModel):
    model_config = ConfigDict(frozen=True)

    what: str  # "GPU tier", "VRAM"...
    have: int | None
    rough_minimum: int
    verdict: Verdict  # pass, warning (below the rough minimum) or unknown (part missing)
    message: str


class WorkloadGuide(BaseModel):
    workload: str | None
    label: str = (
        "Rough guide only: RigCraft's rule of thumb from the parts' tiers and memory sizes. "
        "Check independent benchmark reviews before buying."
    )
    lines: list[GuideLine] = []
    balance: str | None = None
    reviews: list[str] = [
        "https://www.techpowerup.com/review/",
        "https://gamersnexus.net/",
        "https://www.youtube.com/@Hardwareunboxed",
    ]
    message: str | None = None


class Preset(BaseModel):
    """One starter build from data/presets.yaml."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    slug: str
    name: str
    workload: Workload
    description: str
    radiator_position: RadiatorPosition | None = None
    stock_cooler: bool = False
    part_slugs: list[str] = Field(min_length=1)


class HiddenPreset(BaseModel):
    slug: str
    name: str
    unverified_parts: list[str]


class PresetList(BaseModel):
    presets: list[Preset]
    hidden: list[HiddenPreset]  # shown once every part in them is verified
    pricing: str = (
        "Not available yet: preset totals will come from real price snapshots, with their "
        "date, once the price tracker is running."
    )


class AdviceIn(BaseModel):
    """Parts by slug plus the advisor's own inputs. Nothing here has a guessed default
    except the two UPS settings, and those are shown back with the result."""

    model_config = ConfigDict(extra="forbid")

    part_slugs: list[str] = Field(min_length=1, max_length=20)
    radiator_position: RadiatorPosition | None = None
    stock_cooler: bool = False
    workload: Workload | None = None
    monitor_w: int | None = Field(default=None, ge=0, le=1000)
    ups_power_factor: float = Field(default=DEFAULT_UPS_POWER_FACTOR, gt=0, le=1)
    ups_runtime_margin: float = Field(default=DEFAULT_UPS_RUNTIME_MARGIN, ge=1, le=3)


class SetupAdvice(BaseModel):
    power: PowerAdvice
    ups: UpsAdvice
    airflow: list[ChecklistItem]
    workload: WorkloadGuide
