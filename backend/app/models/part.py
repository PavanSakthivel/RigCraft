"""The parts table: one row per YAML file in data/parts, filled by the seed command."""

from datetime import date

from sqlalchemy import JSON, Date, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


class Part(Base):
    __tablename__ = "parts"

    id: Mapped[int] = mapped_column(primary_key=True)
    slug: Mapped[str] = mapped_column(String(100), unique=True)
    category: Mapped[str] = mapped_column(String(20), index=True)
    brand: Mapped[str] = mapped_column(String(100))
    model: Mapped[str] = mapped_column(String(200))

    # Provenance: where every value came from, and whether a person has checked it.
    spec_source_url: Mapped[str] = mapped_column(String(500))
    manual_url: Mapped[str | None] = mapped_column(String(500))
    spec_status: Mapped[str] = mapped_column(String(20))
    verified_at: Mapped[date | None] = mapped_column(Date)

    # The category's spec block, already validated by PartRecord. Fields the maker
    # doesn't publish are simply missing from this dict, never stored as 0.
    specs: Mapped[dict] = mapped_column(JSON)
