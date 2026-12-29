from fastapi import APIRouter, HTTPException
from sqlalchemy import select

from app.db import DbSession
from app.models import Part
from app.schemas.builds import PartOut
from app.schemas.parts import Category

router = APIRouter()


@router.get("")
def list_parts(db: DbSession, category: Category | None = None) -> list[PartOut]:
    query = select(Part).order_by(Part.category, Part.brand, Part.model, Part.slug)
    if category is not None:
        query = query.where(Part.category == category.value)
    return [PartOut.model_validate(part) for part in db.scalars(query)]


@router.get("/{slug}")
def get_part(slug: str, db: DbSession) -> PartOut:
    part = db.scalars(select(Part).where(Part.slug == slug)).one_or_none()
    if part is None:
        raise HTTPException(404, f"No part with slug '{slug}'")
    return PartOut.model_validate(part)
