import pytest
from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.config import Config
from alembic.migration import MigrationContext
from sqlalchemy import inspect, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from app.catalog import CatalogError, load_catalog
from app.config import BACKEND_DIR
from app.db import Base
from app.models import Part, SavedBuild, SavedBuildPart
from app.schemas.parts import PartRecord
from app.seed import main as seed_main
from app.seed import seed_parts


def example_psu(slug="example-psu", **spec_changes):
    specs = {
        "wattage_w": 750,
        "form_factor": "atx",
        "length_mm": 150,
        "atx_version": "3.1",
        "has_native_12v2x6": True,
    }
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
        "form_factor": "atx",
    }


def test_unpublished_specs_are_left_out_not_zero(engine):
    catalog = load_catalog()
    seed(engine, catalog)

    with Session(engine) as session:
        case = session.scalars(select(Part).where(Part.slug == "lian-li-lancool-216")).one()
    expected = next(p for p in catalog if p.slug == "lian-li-lancool-216")
    assert case.specs["max_gpu_length_mm"] == 392
    assert "max_gpu_length_with_front_rad_mm" not in case.specs
    assert case.verified_at == expected.verified_at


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


def test_seed_adds_updates_and_removes_in_one_run(engine):
    seed(engine, [example_psu("keep"), example_psu("update", wattage_w=750), example_psu("drop")])

    result = seed(
        engine,
        [example_psu("keep"), example_psu("update", wattage_w=850), example_psu("add")],
    )

    assert result.added == ["add"]
    assert result.updated == ["update"]
    assert result.removed == ["drop"]
    assert result.unchanged == 1


def test_changing_non_spec_column_marks_part_updated(engine):
    seed(engine, [example_psu()])
    changed = example_psu().model_copy(update={"brand": "Other"})

    result = seed(engine, [changed])

    assert result.updated == ["example-psu"]
    with Session(engine) as session:
        assert session.scalars(select(Part)).one().brand == "Other"


def test_part_to_record_round_trips(engine):
    psu = example_psu()
    [catalog_part, *_] = load_catalog()
    seed(engine, [psu, catalog_part])

    with Session(engine) as session:
        rows = {p.slug: p for p in session.scalars(select(Part))}

    assert rows[psu.slug].to_record() == psu
    assert rows[catalog_part.slug].to_record() == catalog_part


def test_migrations_downgrade_and_upgrade_round_trip(engine):
    config = Config(BACKEND_DIR / "alembic.ini")
    config.set_main_option("sqlalchemy.url", f"sqlite:///{engine.url.database}")

    command.downgrade(config, "base")
    tables_after_down = set(inspect(engine).get_table_names())
    assert {"parts", "builds", "build_parts"}.isdisjoint(tables_after_down)

    command.upgrade(config, "head")
    tables_after_up = set(inspect(engine).get_table_names())
    assert {"parts", "builds", "build_parts"}.issubset(tables_after_up)


def test_seed_main_prints_summary(engine, monkeypatch, capsys):
    monkeypatch.setattr("app.seed.SessionLocal", sessionmaker(bind=engine))
    monkeypatch.setattr("app.seed.load_catalog", lambda: [example_psu()])

    seed_main()

    assert "Seeded 1 parts: 1 added" in capsys.readouterr().out


def test_seed_main_exits_on_catalog_error(monkeypatch):
    def broken():
        raise CatalogError(["x: broken"])

    monkeypatch.setattr("app.seed.load_catalog", broken)

    with pytest.raises(SystemExit, match="x: broken"):
        seed_main()


def test_seed_main_exits_when_deleted_part_is_used_by_saved_build(engine, monkeypatch):
    seed(engine, [example_psu("in-use")])
    with Session(engine) as session, session.begin():
        part = session.scalars(select(Part).where(Part.slug == "in-use")).one()
        session.add(SavedBuild(slug="abc", parts=[SavedBuildPart(position=0, part=part)]))

    monkeypatch.setattr("app.seed.SessionLocal", sessionmaker(bind=engine))
    monkeypatch.setattr("app.seed.load_catalog", lambda: [])

    with pytest.raises(SystemExit, match="still used by a saved build"):
        seed_main()
