from datetime import date
from enum import StrEnum
from typing import Annotated, Any, Literal, Self

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    HttpUrl,
    NonNegativeInt,
    PositiveFloat,
    PositiveInt,
    ValidationInfo,
    field_validator,
    model_validator,
)


class Category(StrEnum):
    CPU = "cpu"
    MOTHERBOARD = "motherboard"
    RAM = "ram"
    GPU = "gpu"
    STORAGE = "storage"
    COOLER = "cooler"
    PSU = "psu"
    CASE = "case"


class SpecStatus(StrEnum):
    VERIFIED = "verified"
    UNVERIFIED = "unverified"


class MemoryType(StrEnum):
    DDR4 = "ddr4"
    DDR5 = "ddr5"


class StorageInterface(StrEnum):
    SATA = "sata"
    NVME = "nvme"


class FormFactor(StrEnum):
    ATX = "atx"
    MICRO_ATX = "micro_atx"
    MINI_ITX = "mini_itx"


class GpuPowerConnector(StrEnum):
    NONE = "none"  # powered by the PCIe slot alone
    EIGHT_PIN = "8pin"
    TWELVE_V_2X6 = "12v2x6"  # also sold as 16-pin / 12VHPWR


class GpuMaker(StrEnum):
    """Who makes the graphics chip, whatever brand is on the card."""

    NVIDIA = "nvidia"
    AMD = "amd"
    INTEL = "intel"


class CoolerType(StrEnum):
    AIR = "air"
    AIO = "aio"


class PsuFormFactor(StrEnum):
    ATX = "atx"
    SFX = "sfx"
    SFX_L = "sfx_l"


class AtxVersion(StrEnum):
    V2 = "2.x"
    V3_0 = "3.0"
    V3_1 = "3.1"


class StorageFormFactor(StrEnum):
    M2_2280 = "m2_2280"
    SATA_2_5 = "2.5in"


Tier = Annotated[int, Field(ge=1, le=5)]
RadiatorSize = Literal[120, 140, 240, 280, 360, 420]


class Spec(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class CpuSpecs(Spec):
    socket: str
    tdp_w: PositiveInt
    memory_types_supported: list[MemoryType] = Field(min_length=1)
    performance_tier: Tier
    max_turbo_power_w: PositiveInt | None = None
    # The cooler in the retail box. None = the maker doesn't say; False = none included.
    cooler_included: bool | None = None
    included_cooler: str | None = None  # its name, e.g. "AMD Wraith Stealth"
    included_cooler_height_mm: PositiveFloat | None = None
    # Where the maker names the boxed cooler, when that isn't the CPU's own page.
    included_cooler_source_url: HttpUrl | None = None

    @model_validator(mode="after")
    def check_included_cooler(self) -> Self:
        named = (self.included_cooler, self.included_cooler_height_mm)
        if self.cooler_included is not True and any(v is not None for v in named):
            raise ValueError("included cooler details need cooler_included: true")
        if self.cooler_included is True and self.included_cooler is None:
            raise ValueError("cooler_included: true needs the cooler's name")
        return self


class MotherboardSpecs(Spec):
    socket: str
    chipset: str
    form_factor: FormFactor
    memory_type: MemoryType
    ram_slots: PositiveInt
    m2_slots: NonNegativeInt
    # Whether using an M.2 slot switches off SATA ports (or the reverse). None = not looked
    # up yet; False = the maker's storage footnotes list no such sharing.
    m2_shares_sata: bool | None = None
    m2_sata_sharing_notes: str | None = None  # the maker's words, when it shares

    @model_validator(mode="after")
    def check_sharing_notes(self) -> Self:
        if self.m2_sata_sharing_notes is not None and self.m2_shares_sata is not True:
            raise ValueError("m2_sata_sharing_notes needs m2_shares_sata: true")
        return self


class RamSpecs(Spec):
    memory_type: MemoryType
    modules_count: PositiveInt
    capacity_gb: PositiveInt  # whole kit, not per stick
    speed_mts: PositiveInt
    module_height_mm: PositiveFloat | None = None


class GpuSpecs(Spec):
    length_mm: PositiveFloat
    width_mm: PositiveFloat
    slot_thickness: PositiveFloat
    tbp_w: PositiveInt
    power_connector_type: GpuPowerConnector
    recommended_psu_w: PositiveInt
    vram_gb: PositiveInt
    performance_tier: Tier
    gpu_maker: GpuMaker


class StorageSpecs(Spec):
    interface: StorageInterface
    form_factor: StorageFormFactor
    capacity_gb: PositiveInt
    pcie_gen: PositiveInt | None = None  # NVMe only


class CoolerSpecs(Spec):
    cooler_type: CoolerType
    supported_sockets: list[str] = Field(min_length=1)
    height_mm: PositiveFloat | None = None  # air only
    ram_clearance_mm: PositiveFloat | None = None  # air only
    radiator_size_mm: RadiatorSize | None = None  # AIO only
    radiator_thickness_mm: PositiveFloat | None = None
    fan_thickness_mm: PositiveFloat | None = None

    @model_validator(mode="after")
    def check_fields_for_cooler_type(self) -> Self:
        if self.cooler_type is CoolerType.AIR and self.height_mm is None:
            raise ValueError("air coolers need height")
        if self.cooler_type is CoolerType.AIO and self.radiator_size_mm is None:
            raise ValueError("AIO coolers need radiator size")
        return self


class PsuSpecs(Spec):
    wattage_w: PositiveInt
    form_factor: PsuFormFactor
    atx_version: AtxVersion
    has_native_12v2x6: bool
    length_mm: PositiveFloat | None = None


class CaseSpecs(Spec):
    supported_form_factors: list[FormFactor] = Field(min_length=1)
    max_gpu_length_mm: PositiveFloat
    max_cooler_height_mm: PositiveFloat
    max_psu_length_mm: PositiveFloat
    supported_psu_form_factors: list[PsuFormFactor] = Field(min_length=1)
    front_radiator_sizes_mm: list[RadiatorSize]  # [] = maker says none fit
    top_radiator_sizes_mm: list[RadiatorSize]
    max_gpu_length_with_front_rad_mm: PositiveFloat | None = None
    max_gpu_length_includes_front_fans: bool | None = None
    front_rad_max_thickness_mm: PositiveFloat | None = None  # radiator + fans combined
    top_rad_max_thickness_mm: PositiveFloat | None = None  # radiator + fans combined
    included_fans_summary: str | None = None


SPEC_MODELS: dict[Category, type[Spec]] = {
    Category.CPU: CpuSpecs,
    Category.MOTHERBOARD: MotherboardSpecs,
    Category.RAM: RamSpecs,
    Category.GPU: GpuSpecs,
    Category.STORAGE: StorageSpecs,
    Category.COOLER: CoolerSpecs,
    Category.PSU: PsuSpecs,
    Category.CASE: CaseSpecs,
}

NEEDS_MANUAL = {Category.CASE, Category.MOTHERBOARD, Category.COOLER}


class PartRecord(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    slug: str = Field(pattern=r"^[a-z0-9]+(-[a-z0-9]+)*$")
    category: Category
    brand: str = Field(min_length=1)
    model: str = Field(min_length=1)
    spec_source_url: HttpUrl
    manual_url: HttpUrl | None = None
    spec_status: SpecStatus
    verified_at: date | None = None
    specs: Spec

    @field_validator("specs", mode="before")
    @classmethod
    def validate_specs_for_category(cls, value: Any, info: ValidationInfo) -> Any:
        spec_model = SPEC_MODELS.get(info.data.get("category"))
        if spec_model is None:
            return value
        return spec_model.model_validate(value)

    @model_validator(mode="after")
    def check_record(self) -> Self:
        if self.category in NEEDS_MANUAL and self.manual_url is None:
            raise ValueError(f"{self.category} parts need manual_url")
        if self.spec_status is SpecStatus.VERIFIED and self.verified_at is None:
            raise ValueError("verified parts need verified_at")
        return self
