import pytest
from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.config import Config
from alembic.migration import MigrationContext
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.catalog import load_catalog
from app.config import BACKEND_DIR
from app.db import Base, make_engine
from app.models import Part
from app.schemas.parts import PartRecord
from app.seed import seed_parts


def example_psu(slug="example-psu", **spec_changes):
    specs = {"wattage_w": 750, "length_mm": 150, "atx_version": "3.1", "has_native_12v2x6": True}
    specs.update(spec_changes)
    return PartRecord.model_validate(
        {
            "slug": slug,
            "category": "psu",
            "brand": "Example",
            "model": "Test PSU",
            "spec_source_url": "https://example.com/psu",
            "spec_status": "unverified",
            "specs": specs,
        }
    )


@pytest.fixture
def engine(tmp_path):
    """A fresh SQLite file, built by running the real Alembic migrations."""
    url = f"sqlite:///{(tmp_path / 'test.db').as_posix()}"
    config = Config(BACKEND_DIR / "alembic.ini")
    config.set_main_option("sqlalchemy.url", url)
    command.upgrade(config, "head")

    test_engine = make_engine(url)
    yield test_engine
    test_engine.dispose()


def seed(engine, records):
    with Session(engine) as session, session.begin():
        return seed_parts(session, records)


def all_parts(engine):
    with Session(engine) as session:
        return {p.slug: (p.id, p.specs) for p in session.scalars(select(Part))}


def test_migrations_match_the_models(engine):
    with engine.connect() as conn:
        differences = compare_metadata(MigrationContext.configure(conn), Base.metadata)
    assert differences == [], "models changed: run alembic revision --autogenerate"


def test_seed_adds_new_parts(engine):
    result = seed(engine, [example_psu("psu-a"), example_psu("psu-b")])

    assert result.added == ["psu-a", "psu-b"]
    assert set(all_parts(engine)) == {"psu-a", "psu-b"}


def test_seeding_twice_gives_the_same_result(engine):
    records = [example_psu("psu-a"), example_psu("psu-b")]
    seed(engine, records)
    before = all_parts(engine)

    result = seed(engine, records)

    assert (result.added, result.updated, result.removed) == ([], [], [])
    assert result.unchanged == 2
    assert all_parts(engine) == before


def test_changed_part_is_updated_in_place(engine):
    seed(engine, [example_psu()])
    [(old_id, _)] = all_parts(engine).values()

    result = seed(engine, [example_psu(wattage_w=850)])

    assert result.updated == ["example-psu"]
    new_id, specs = all_parts(engine)["example-psu"]
    assert new_id == old_id
    assert specs["wattage_w"] == 850


def test_specs_are_stored_in_full(engine):
    seed(engine, [example_psu()])

    [(_, specs)] = all_parts(engine).values()

    assert specs == {
        "wattage_w": 750,
        "length_mm": 150.0,
        "atx_version": "3.1",
        "has_native_12v2x6": True,
    }


def test_unpublished_specs_are_left_out_not_zero(engine):
    seed(engine, load_catalog())

    with Session(engine) as session:
        case = session.scalars(select(Part).where(Part.slug == "lian-li-lancool-216")).one()
    assert case.specs["max_gpu_length_mm"] == 392
    assert "max_gpu_length_with_front_rad_mm" not in case.specs
    assert case.verified_at is None


def test_part_whose_file_was_deleted_is_removed(engine):
    seed(engine, [example_psu("psu-a"), example_psu("psu-b")])

    result = seed(engine, [example_psu("psu-a")])

    assert result.removed == ["psu-b"]
    assert set(all_parts(engine)) == {"psu-a"}


def test_foreign_keys_stop_removing_a_part_still_in_use(engine):
    seed(engine, [example_psu("psu-a")])
    # Stand-in for a later table (builds, price_snapshots) that points at parts.
    with engine.begin() as conn:
        conn.execute(text("CREATE TABLE uses_part (part_id INTEGER REFERENCES parts(id))"))
        conn.execute(text("INSERT INTO uses_part SELECT id FROM parts"))

    with pytest.raises(IntegrityError):
        seed(engine, [])

    assert set(all_parts(engine)) == {"psu-a"}  # nothing was half-deleted


def test_real_catalog_seeds_cleanly(engine):
    records = load_catalog()

    seed(engine, records)

    assert len(all_parts(engine)) == len(records)
