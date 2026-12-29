"""What the parts and builds API takes in and sends back."""

from datetime import date, datetime
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, HttpUrl

from app.schemas.analysis import RadiatorPosition
from app.schemas.parts import Category, SpecStatus


class Workload(StrEnum):
    """What the PC is mainly for; the workload guide in Phase 1b reads this."""

    GAMING_1080P = "gaming_1080p"
    GAMING_1440P = "gaming_1440p"
    GAMING_4K = "gaming_4k"
    CREATION = "creation"  # 3D and video work
    LOCAL_AI = "local_ai"


class PartOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    slug: str
    category: Category
    brand: str
    model: str
    spec_source_url: HttpUrl
    manual_url: HttpUrl | None
    spec_status: SpecStatus  # the UI flags "unverified" parts
    verified_at: date | None
    specs: dict[str, Any]  # specs the maker doesn't publish are left out


class PartChoice(BaseModel):
    """A list of parts, given by slug. A slug can repeat for two identical drives."""

    model_config = ConfigDict(extra="forbid")

    part_slugs: list[str] = Field(min_length=1, max_length=20)
    radiator_position: RadiatorPosition | None = None
    stock_cooler: bool = False  # use the cooler in the CPU's box instead of a cooler part


class BuildIn(PartChoice):
    workload: Workload | None = None


class BuildOut(BaseModel):
    slug: str  # the share link is /builds/{slug}
    workload: Workload | None
    radiator_position: RadiatorPosition | None
    stock_cooler: bool
    created_at: datetime
    parts: list[PartOut]
