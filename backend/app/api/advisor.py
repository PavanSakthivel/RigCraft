"""The setup advisor and starter presets."""

from typing import Annotated

from fastapi import APIRouter, Query
from sqlalchemy import select

from app.advisor import advise
from app.advisor.power import DEFAULT_UPS_POWER_FACTOR, DEFAULT_UPS_RUNTIME_MARGIN
from app.advisor.presets import available_presets, load_presets
from app.api.builds import engine_build, find_parts, get_saved
from app.db import DbSession
from app.models import Part
from app.schemas.advisor import AdviceIn, PresetList, SetupAdvice
from app.schemas.builds import Workload

router = APIRouter(tags=["advisor"])


@router.post("/advise")
def advise_parts(body: AdviceIn, db: DbSession) -> SetupAdvice:
    build = engine_build(find_parts(db, body.part_slugs), body.radiator_position, body.stock_cooler)
    return advise(
        build, body.workload, body.monitor_w, body.ups_power_factor, body.ups_runtime_margin
    )


@router.get("/builds/{slug}/advise", tags=["builds"])
def advise_saved_build(
    slug: str,
    db: DbSession,
    monitor_w: Annotated[int | None, Query(ge=0, le=1000)] = None,
    ups_power_factor: Annotated[float, Query(gt=0, le=1)] = DEFAULT_UPS_POWER_FACTOR,
    ups_runtime_margin: Annotated[float, Query(ge=1, le=3)] = DEFAULT_UPS_RUNTIME_MARGIN,
) -> SetupAdvice:
    saved = get_saved(db, slug)
    build = engine_build(
        [item.part for item in saved.parts], saved.radiator_position, saved.stock_cooler
    )
    workload = Workload(saved.workload) if saved.workload else None
    return advise(build, workload, monitor_w, ups_power_factor, ups_runtime_margin)


@router.get("/presets")
def list_presets(db: DbSession) -> PresetList:
    statuses = {slug: status for slug, status in db.execute(select(Part.slug, Part.spec_status))}
    return available_presets(load_presets(), statuses)
