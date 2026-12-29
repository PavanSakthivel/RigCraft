"""What the setup advisor sends back. Every number comes with the sum that produced it."""

from pydantic import BaseModel, ConfigDict

from app.schemas.analysis import Verdict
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
