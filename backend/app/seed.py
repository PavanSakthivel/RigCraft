"""Load the YAML parts catalog into the database.

Run from backend/ after `alembic upgrade head`:
    python -m app.seed

The YAML files are the source of truth. Seeding adds new parts, updates changed
ones in place (so their ids, and anything pointing at them, stay the same) and
removes parts whose file was deleted. Running it twice changes nothing.
"""

from dataclasses import dataclass, field

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.catalog import CatalogError, load_catalog
from app.db import SessionLocal
from app.models import Part
from app.schemas.parts import PartRecord


@dataclass
class SeedResult:
    added: list[str] = field(default_factory=list)
    updated: list[str] = field(default_factory=list)
    removed: list[str] = field(default_factory=list)
    unchanged: int = 0


def part_columns(record: PartRecord) -> dict:
    """Turn a validated PartRecord into the values for one parts row."""
    return {
        "slug": record.slug,
        "category": record.category.value,
        "brand": record.brand,
        "model": record.model,
        "spec_source_url": str(record.spec_source_url),
        "manual_url": str(record.manual_url) if record.manual_url else None,
        "spec_status": record.spec_status.value,
        "verified_at": record.verified_at,
        # Dump the specs model itself: PartRecord declares the field as the bare `Spec`
        # base class, so record.model_dump() would write an empty {} here.
        # exclude_none drops unpublished fields instead of storing them as null.
        "specs": record.specs.model_dump(mode="json", exclude_none=True),
    }


def seed_parts(session: Session, records: list[PartRecord]) -> SeedResult:
    """Make the parts table match `records`. The caller commits."""
    result = SeedResult()
    existing = {part.slug: part for part in session.scalars(select(Part))}

    for record in records:
        values = part_columns(record)
        part = existing.pop(record.slug, None)
        if part is None:
            session.add(Part(**values))
            result.added.append(record.slug)
        elif any(getattr(part, name) != value for name, value in values.items()):
            for name, value in values.items():
                setattr(part, name, value)
            result.updated.append(record.slug)
        else:
            result.unchanged += 1

    # Whatever is left has no YAML file any more. If another table still points
    # at one of these parts, the foreign key stops the delete and nothing is saved.
    for slug, part in existing.items():
        session.delete(part)
        result.removed.append(slug)

    session.flush()
    return result


def main() -> None:
    try:
        records = load_catalog()
    except CatalogError as exc:
        raise SystemExit(str(exc)) from None

    try:
        with SessionLocal() as session, session.begin():
            result = seed_parts(session, records)
    except IntegrityError:
        raise SystemExit(
            "Nothing was changed: a part whose YAML file was deleted is still used by a "
            "saved build. Put the file back, or remove that part from the builds first."
        ) from None

    print(
        f"Seeded {len(records)} parts: {len(result.added)} added, "
        f"{len(result.updated)} updated, {len(result.removed)} removed, "
        f"{result.unchanged} unchanged."
    )
    for label, slugs in (("+", result.added), ("~", result.updated), ("-", result.removed)):
        for slug in slugs:
            print(f"  {label} {slug}")


if __name__ == "__main__":
    main()
