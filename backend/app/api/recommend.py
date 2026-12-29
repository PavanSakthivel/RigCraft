"""The "Help me choose" recommender."""

from fastapi import APIRouter
from sqlalchemy import select

from app.advisor.recommend import recommend
from app.db import DbSession
from app.models import Part
from app.schemas.recommend import Recommendation, RecommendIn

router = APIRouter(tags=["advisor"])


@router.post("/recommend")
def recommend_build(body: RecommendIn, db: DbSession) -> Recommendation:
    """A whole build picked from the catalog for these answers, with a reason per part."""
    catalog = [part.to_record() for part in db.scalars(select(Part))]
    return recommend(catalog, body)
