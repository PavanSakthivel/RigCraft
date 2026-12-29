"""Saved builds: a short share slug and the parts in it, no login needed."""

from datetime import UTC, datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, false
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base
from app.models.part import Part


class SavedBuild(Base):
    __tablename__ = "builds"

    id: Mapped[int] = mapped_column(primary_key=True)
    slug: Mapped[str] = mapped_column(String(16), unique=True)
    workload: Mapped[str | None] = mapped_column(String(20))
    radiator_position: Mapped[str | None] = mapped_column(String(10))
    stock_cooler: Mapped[bool] = mapped_column(Boolean, default=False, server_default=false())
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC)
    )

    parts: Mapped[list["SavedBuildPart"]] = relationship(
        back_populates="build",
        order_by="SavedBuildPart.position",
        cascade="all, delete-orphan",
    )


class SavedBuildPart(Base):
    """One part in a build. `position` keeps the user's order and allows two identical SSDs."""

    __tablename__ = "build_parts"

    build_id: Mapped[int] = mapped_column(
        ForeignKey("builds.id", ondelete="CASCADE"), primary_key=True
    )
    position: Mapped[int] = mapped_column(Integer, primary_key=True)
    # No ondelete: a part that a saved build uses can't be deleted (the seed stops instead).
    part_id: Mapped[int] = mapped_column(ForeignKey("parts.id"), index=True)

    build: Mapped[SavedBuild] = relationship(back_populates="parts")
    part: Mapped[Part] = relationship(lazy="joined")
