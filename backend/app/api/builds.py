"""Shareable builds and the compatibility report, no login needed."""

import secrets
from datetime import UTC

from fastapi import APIRouter, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import DbSession
from app.models import Part, SavedBuild, SavedBuildPart
from app.rules import CHECKS
from app.rules.engine import Build, run_checks
from app.schemas.analysis import BuildReport, RadiatorPosition
from app.schemas.builds import BuildIn, BuildOut, PartChoice, PartOut

router = APIRouter()


def find_parts(db: Session, slugs: list[str]) -> list[Part]:
    """The parts for these slugs, in the same order. Unknown slugs give 422."""
    found = {part.slug: part for part in db.scalars(select(Part).where(Part.slug.in_(slugs)))}
    unknown = sorted({slug for slug in slugs if slug not in found})
    if unknown:
        raise HTTPException(422, f"No part with slug: {', '.join(unknown)}")
    return [found[slug] for slug in slugs]


def engine_build(
    parts: list[Part], radiator_position: str | None, stock_cooler: bool = False
) -> Build:
    """Turn database rows into the engine's Build. Two GPUs, CPUs, etc. give 422, and so
    does a stock cooler next to a cooler part or with a CPU that has none in the box."""
    position = RadiatorPosition(radiator_position) if radiator_position else None
    try:
        return Build([part.to_record() for part in parts], position, stock_cooler)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from None


def get_saved(db: Session, slug: str) -> SavedBuild:
    build = db.scalars(select(SavedBuild).where(SavedBuild.slug == slug)).one_or_none()
    if build is None:
        raise HTTPException(404, f"No build with slug '{slug}'")
    return build


def build_out(build: SavedBuild) -> BuildOut:
    return BuildOut(
        slug=build.slug,
        workload=build.workload,
        radiator_position=build.radiator_position,
        stock_cooler=build.stock_cooler,
        # SQLite hands times back without their time zone; they are stored in UTC.
        created_at=build.created_at.replace(tzinfo=build.created_at.tzinfo or UTC),
        parts=[PartOut.model_validate(item.part) for item in build.parts],
    )


def new_slug(db: Session) -> str:
    """8 random URL-safe characters, so share links can't be guessed by counting."""
    while True:
        slug = secrets.token_urlsafe(6)
        if db.scalars(select(SavedBuild.id).where(SavedBuild.slug == slug)).first() is None:
            return slug


@router.post("/analyze", tags=["analyze"])
def analyze(choice: PartChoice, db: DbSession) -> BuildReport:
    """Run every compatibility check on parts that haven't been saved as a build."""
    parts = find_parts(db, choice.part_slugs)
    return run_checks(engine_build(parts, choice.radiator_position, choice.stock_cooler), CHECKS)


@router.post("/builds", status_code=201, tags=["builds"])
def create_build(body: BuildIn, db: DbSession) -> BuildOut:
    parts = find_parts(db, body.part_slugs)
    engine_build(parts, body.radiator_position, body.stock_cooler)  # same rules as /analyze

    build = SavedBuild(
        slug=new_slug(db),
        workload=body.workload,
        radiator_position=body.radiator_position,
        stock_cooler=body.stock_cooler,
        parts=[SavedBuildPart(position=i, part=part) for i, part in enumerate(parts)],
    )
    db.add(build)
    db.commit()
    return build_out(build)


@router.get("/builds/{slug}", tags=["builds"])
def get_build(slug: str, db: DbSession) -> BuildOut:
    return build_out(get_saved(db, slug))


@router.get("/builds/{slug}/analyze", tags=["builds", "analyze"])
def analyze_build(slug: str, db: DbSession) -> BuildReport:
    build = get_saved(db, slug)
    parts = [item.part for item in build.parts]
    return run_checks(engine_build(parts, build.radiator_position, build.stock_cooler), CHECKS)
