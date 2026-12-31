"""The parts, builds and analyze endpoints, against a throwaway migrated database."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.config import settings
from app.db import get_db
from app.main import app
from app.models import SavedBuild
from app.schemas.parts import PartRecord
from app.seed import seed_parts

SPECS = {
    "cpu": {
        "socket": "AM5",
        "tdp_w": 105,
        "memory_types_supported": ["ddr5"],
        "performance_tier": 3,
    },
    "motherboard": {
        "socket": "AM5",
        "chipset": "B650",
        "form_factor": "atx",
        "memory_type": "ddr5",
        "ram_slots": 4,
        "m2_slots": 2,
    },
    "ram": {
        "memory_type": "ddr5",
        "modules_count": 2,
        "capacity_gb": 32,
        "speed_mts": 6000,
        "module_height_mm": 35,
    },
    "gpu": {
        "length_mm": 280,
        "width_mm": 120,
        "slot_thickness": 2.5,
        "tbp_w": 220,
        "power_connector_type": "8pin",
        "recommended_psu_w": 650,
        "gpu_maker": "nvidia",
        "vram_gb": 12,
        "performance_tier": 3,
    },
    "storage": {"interface": "nvme", "form_factor": "m2_2280", "capacity_gb": 1000, "pcie_gen": 4},
    "cooler": {
        "cooler_type": "air",
        "supported_sockets": ["AM5"],
        "height_mm": 150,
        "ram_clearance_mm": 40,
    },
    "psu": {
        "wattage_w": 750,
        "form_factor": "atx",
        "length_mm": 150,
        "atx_version": "3.1",
        "has_native_12v2x6": True,
    },
    "case": {
        "supported_form_factors": ["atx"],
        "max_gpu_length_mm": 350,
        "max_cooler_height_mm": 170,
        "max_psu_length_mm": 200,
        "supported_psu_form_factors": ["atx"],
        "front_radiator_sizes_mm": [240, 360],
        "top_radiator_sizes_mm": [240],
    },
}
FULL_BUILD = [f"test-{category}" for category in SPECS]


def record(category, slug=None, **specs):
    return PartRecord.model_validate(
        {
            "slug": slug or f"test-{category}",
            "category": category,
            "brand": "Example",
            "model": f"Test {category}",
            "spec_source_url": f"https://example.com/{category}",
            "manual_url": "https://example.com/manual",
            "spec_status": "unverified",
            "specs": SPECS[category] | specs,
        }
    )


CATALOG = [record(category) for category in SPECS] + [
    record("gpu", "test-gpu-2"),
    record("cooler", "test-aio", cooler_type="aio", height_mm=None, radiator_size_mm=360),
    record(
        "cpu",
        "test-boxed-cpu",
        cooler_included=True,
        included_cooler="Boxed Cooler",
        included_cooler_height_mm=58,
    ),
]
STOCK_BUILD = ["test-boxed-cpu"] + [
    slug for slug in FULL_BUILD if slug not in ("test-cpu", "test-cooler")
]


@pytest.fixture
def client(engine):
    with Session(engine) as session, session.begin():
        seed_parts(session, CATALOG)

    def test_db():
        with Session(engine, autoflush=False, expire_on_commit=False) as session:
            yield session

    app.dependency_overrides[get_db] = test_db
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_list_parts_filtered_by_category(client):
    response = client.get("/parts", params={"category": "gpu"})

    assert response.status_code == 200
    assert [p["slug"] for p in response.json()] == ["test-gpu", "test-gpu-2"]


def test_list_all_parts(client):
    assert len(client.get("/parts").json()) == len(CATALOG)


def test_get_one_part_includes_status_and_leaves_unpublished_specs_out(client):
    part = client.get("/parts/test-cpu").json()

    assert part["spec_status"] == "unverified"
    assert part["specs"]["socket"] == "AM5"
    assert "max_turbo_power_w" not in part["specs"]


def test_unknown_part_is_404(client):
    assert client.get("/parts/no-such-part").status_code == 404


def test_unknown_category_is_422(client):
    assert client.get("/parts", params={"category": "monitor"}).status_code == 422


def test_saved_build_round_trips(client):
    created = client.post("/builds", json={"part_slugs": FULL_BUILD, "workload": "gaming_1440p"})
    assert created.status_code == 201
    slug = created.json()["slug"]
    assert len(slug) == 8

    fetched = client.get(f"/builds/{slug}").json()

    assert fetched["workload"] == "gaming_1440p"
    assert [p["slug"] for p in fetched["parts"]] == FULL_BUILD
    assert fetched == created.json()
    assert fetched["created_at"].endswith("Z")


def test_two_identical_drives_can_be_saved(client):
    slugs = ["test-storage", "test-storage"]

    slug = client.post("/builds", json={"part_slugs": slugs}).json()["slug"]

    assert [p["slug"] for p in client.get(f"/builds/{slug}").json()["parts"]] == slugs


def test_two_gpus_are_rejected(client, engine):
    response = client.post("/builds", json={"part_slugs": ["test-gpu", "test-gpu-2"]})

    assert response.status_code == 422
    assert "only have one gpu" in response.json()["detail"]
    with Session(engine) as session:
        assert session.scalars(select(SavedBuild)).all() == []


@pytest.mark.parametrize("path", ["/builds", "/analyze"])
def test_unknown_part_in_a_list_is_422_and_named(client, path):
    response = client.post(path, json={"part_slugs": ["test-gpu", "made-up-gpu"]})

    assert response.status_code == 422
    assert "made-up-gpu" in response.json()["detail"]


@pytest.mark.parametrize("body", [{"part_slugs": []}, {"part_slugs": ["test-gpu"], "x": 1}])
def test_bad_request_bodies_are_422(client, body):
    assert client.post("/builds", json=body).status_code == 422


def test_unknown_build_is_404(client):
    assert client.get("/builds/nope").status_code == 404
    assert client.get("/builds/nope/analyze").status_code == 404


def test_analyze_a_full_build_that_fits(client):
    report = client.post("/analyze", json={"part_slugs": FULL_BUILD}).json()

    assert report["compatible"] is True
    assert report["counts"]["pass"] == len(report["results"]) > 0


def test_analyze_gives_unknown_not_pass_when_a_spec_is_missing(client):
    """test-case doesn't publish a GPU limit with a front radiator, and test-aio has no
    published thickness, so the front-radiator check can't run."""
    slugs = [s for s in FULL_BUILD if s != "test-cooler"] + ["test-aio"]

    report = client.post("/analyze", json={"part_slugs": slugs, "radiator_position": "front"})

    report = report.json()
    [result] = [r for r in report["results"] if r["check_id"] == "gpu-length-front-radiator"]
    assert result["verdict"] == "unknown"
    assert "cooler.radiator_thickness_mm" in result["missing_fields"]
    assert report["compatible"] is False


def test_saved_build_analysis_uses_its_radiator_position(client):
    created = client.post(
        "/builds", json={"part_slugs": FULL_BUILD, "radiator_position": "top"}
    ).json()

    report = client.get(f"/builds/{created['slug']}/analyze").json()

    assert report["compatible"] is True  # air cooler: radiator checks don't apply
    assert {s["check_id"] for s in report["not_applicable"]} == {
        "radiator-size",
        "radiator-thickness",
        "gpu-length-front-radiator",
    }


def test_seed_cannot_remove_a_part_that_a_saved_build_uses(client, engine):
    client.post("/builds", json={"part_slugs": ["test-gpu-2"]})
    without_it = [r for r in CATALOG if r.slug != "test-gpu-2"]

    with pytest.raises(IntegrityError, match="FOREIGN KEY"):
        with Session(engine) as session, session.begin():
            seed_parts(session, without_it)

    assert client.get("/parts/test-gpu-2").status_code == 200


@pytest.mark.parametrize("path", ["/builds", "/analyze"])
@pytest.mark.parametrize(
    "body",
    [
        {"part_slugs": ["test-gpu"], "radiator_position": "side"},
        {"part_slugs": ["test-storage"] * 21},
        {"part_slugs": "test-gpu"},
        None,
        {"part_slugs": ["test-gpu", "test-gpu"]},
    ],
    ids=["bad-rad-pos", "too-many-slugs", "slugs-as-string", "missing-body", "duplicate-gpu"],
)
def test_invalid_build_and_analyze_bodies_are_422(client, path, body):
    if body is None:
        response = client.post(path)
    else:
        response = client.post(path, json=body)

    assert response.status_code == 422


def test_invalid_workload_on_builds_is_422(client):
    response = client.post("/builds", json={"part_slugs": ["test-gpu"], "workload": "mining"})

    assert response.status_code == 422


def test_twenty_identical_drives_can_be_saved(client):
    response = client.post("/builds", json={"part_slugs": ["test-storage"] * 20})

    assert response.status_code == 201
    assert len(response.json()["parts"]) == 20


def test_analyze_does_not_save_a_build(client, engine):
    response = client.post("/analyze", json={"part_slugs": FULL_BUILD})

    assert response.status_code == 200
    with Session(engine) as session:
        assert session.scalars(select(SavedBuild)).all() == []


def test_analyze_aio_at_top_reports_radiator_size_error(client):
    slugs = [s for s in FULL_BUILD if s != "test-cooler"] + ["test-aio"]

    report = client.post("/analyze", json={"part_slugs": slugs, "radiator_position": "top"}).json()

    [result] = [r for r in report["results"] if r["check_id"] == "radiator-size"]
    assert result["verdict"] == "error"
    assert "only takes 240 mm" in result["message"]
    assert report["compatible"] is False
    assert report["counts"]["error"] >= 1


def test_saved_build_preserves_order_and_matches_analyze(client):
    slugs = list(reversed(FULL_BUILD))
    created = client.post("/builds", json={"part_slugs": slugs}).json()

    assert [p["slug"] for p in created["parts"]] == slugs
    saved_report = client.get(f"/builds/{created['slug']}/analyze").json()
    direct_report = client.post("/analyze", json={"part_slugs": slugs}).json()
    assert saved_report == direct_report


def test_two_builds_get_distinct_slugs(client):
    first = client.post("/builds", json={"part_slugs": ["test-gpu"]}).json()["slug"]
    second = client.post("/builds", json={"part_slugs": ["test-gpu"]}).json()["slug"]

    assert first != second


def test_saved_aio_build_without_position_reports_missing_choice(client):
    slugs = [s for s in FULL_BUILD if s != "test-cooler"] + ["test-aio"]
    created = client.post("/builds", json={"part_slugs": slugs}).json()

    report = client.get(f"/builds/{created['slug']}/analyze").json()

    [result] = [r for r in report["results"] if r["check_id"] == "radiator-size"]
    assert result["verdict"] == "unknown"
    assert result["missing_choices"] == ["build.radiator_position"]


def test_partial_build_analyze_returns_200_and_incompatible(client):
    response = client.post("/analyze", json={"part_slugs": ["test-gpu"]})

    assert response.status_code == 200
    assert response.json()["compatible"] is False


def test_list_parts_order_is_deterministic_and_hides_id(client):
    parts = client.get("/parts").json()

    keys = [(p["category"], p["brand"], p["model"], p["slug"]) for p in parts]
    assert keys == sorted(keys)
    assert all("id" not in p for p in parts)


def test_404_detail_contains_slug(client):
    part_resp = client.get("/parts/missing-part-slug")
    assert part_resp.status_code == 404
    assert "missing-part-slug" in part_resp.json()["detail"]

    build_resp = client.get("/builds/missing-build-slug")
    assert build_resp.status_code == 404
    assert "missing-build-slug" in build_resp.json()["detail"]


def test_cors_preflight_allows_configured_origin_and_blocks_others(client):
    allowed_origin = settings.cors_origins[0]
    allowed = client.options(
        "/parts",
        headers={"Origin": allowed_origin, "Access-Control-Request-Method": "GET"},
    )
    assert allowed.headers.get("access-control-allow-origin") == allowed_origin

    blocked = client.options(
        "/parts",
        headers={"Origin": "https://evil.example", "Access-Control-Request-Method": "GET"},
    )
    assert "access-control-allow-origin" not in blocked.headers


# Setup advisor ------------------------------------------------------------------------

AIRLESS_BUILD = [slug for slug in FULL_BUILD if slug != "test-cooler"]


def test_advise_returns_every_section_with_its_method(client):
    body = {"part_slugs": AIRLESS_BUILD + ["test-aio"], "radiator_position": "front"}
    advice = client.post("/advise", json=body | {"workload": "gaming_1440p", "monitor_w": 40})

    assert advice.status_code == 200
    data = advice.json()
    assert data["power"]["verdict"] == "pass" and data["power"]["method"]
    assert data["ups"]["verdict"] == "pass" and "40 W monitor" in data["ups"]["method"]
    assert {item["topic"] for item in data["airflow"]} >= {"Radiator mount", "Included fans"}
    assert data["workload"]["workload"] == "1440p gaming"


def test_advise_without_monitor_watts_leaves_the_ups_unknown(client):
    data = client.post("/advise", json={"part_slugs": AIRLESS_BUILD}).json()

    assert data["ups"]["verdict"] == "unknown"
    assert data["ups"]["missing_inputs"] == ["monitor_w"]
    assert data["workload"]["message"] == "Choose what the PC is mainly for."


@pytest.mark.parametrize(
    "extra", [{"ups_power_factor": 0}, {"ups_runtime_margin": 0.5}, {"monitor_w": -1}]
)
def test_advise_rejects_impossible_settings(client, extra):
    assert client.post("/advise", json={"part_slugs": AIRLESS_BUILD} | extra).status_code == 422


def test_saved_build_advice_uses_its_workload_and_query_settings(client):
    body = {"part_slugs": AIRLESS_BUILD, "workload": "gaming_4k"}
    slug = client.post("/builds", json=body).json()["slug"]

    data = client.get(f"/builds/{slug}/advise?monitor_w=30&ups_runtime_margin=1.5").json()

    assert data["workload"]["workload"] == "4K gaming"
    assert data["ups"]["runtime_margin"] == 1.5
    assert client.get("/builds/nope/advise").status_code == 404


def test_presets_are_hidden_while_their_parts_are_unverified(client):
    data = client.get("/presets").json()

    assert data["presets"] == []
    assert data["hidden"] and "Not available yet" in data["pricing"]


def test_presets_show_once_the_database_says_their_parts_are_verified(client, engine):
    """The database stores spec_status as a plain string, so compare by value."""
    from app.advisor.presets import load_presets
    from app.models import Part

    preset = load_presets()[0]
    with Session(engine) as session, session.begin():
        session.add_all(
            Part(
                slug=slug,
                category="cpu",
                brand="x",
                model=slug,
                spec_status="verified",
                spec_source_url="https://example.com",
                specs={},
            )
            for slug in preset.part_slugs
        )

    data = client.get("/presets").json()

    assert preset.slug in [p["slug"] for p in data["presets"]]


def test_presets_stay_hidden_when_parts_exist_in_db_as_unverified(client, engine):
    from app.advisor.presets import load_presets
    from app.models import Part

    preset = load_presets()[0]
    with Session(engine) as session, session.begin():
        session.add_all(
            Part(
                slug=slug,
                category="cpu",
                brand="x",
                model=slug,
                spec_status="unverified",
                spec_source_url="https://example.com",
                specs={},
            )
            for slug in preset.part_slugs
        )

    data = client.get("/presets").json()

    assert preset.slug not in [p["slug"] for p in data["presets"]]
    [hidden] = [h for h in data["hidden"] if h["slug"] == preset.slug]
    assert hidden["unverified_parts"] == preset.part_slugs


@pytest.mark.parametrize(
    "body",
    [
        {"part_slugs": ["test-gpu", "no-such-slug"]},
        {"part_slugs": ["test-gpu", "test-gpu-2"]},
    ],
    ids=["unknown-slug", "duplicate-gpu"],
)
def test_advise_rejects_unknown_or_duplicate_parts(client, body):
    assert client.post("/advise", json=body).status_code == 422


@pytest.mark.parametrize(
    "query",
    ["monitor_w=-1", "ups_power_factor=0", "ups_runtime_margin=0.5"],
)
def test_saved_build_advice_rejects_impossible_query_settings(client, query):
    slug = client.post("/builds", json={"part_slugs": AIRLESS_BUILD}).json()["slug"]

    assert client.get(f"/builds/{slug}/advise?{query}").status_code == 422


def test_stock_cooler_build_is_saved_analyzed_and_advised(client):
    created = client.post("/builds", json={"part_slugs": STOCK_BUILD, "stock_cooler": True})
    assert created.status_code == 201
    slug = created.json()["slug"]
    assert client.get(f"/builds/{slug}").json()["stock_cooler"] is True

    report = client.get(f"/builds/{slug}/analyze").json()
    height = next(r for r in report["results"] if r["check_id"] == "cooler-height")
    assert height["verdict"] == "pass"
    assert height["math"] == "58 mm CPU cooler vs 170 mm limit"
    assert height["links"][0]["slug"] == "test-boxed-cpu--stock-cooler"

    advice = client.get(f"/builds/{slug}/advise").json()
    cooler_line = next(i for i in advice["airflow"] if i["topic"] == "Cooler height")
    assert cooler_line["verdict"] == "pass"


def test_saved_builds_default_to_no_stock_cooler(client):
    created = client.post("/builds", json={"part_slugs": FULL_BUILD}).json()
    assert created["stock_cooler"] is False


@pytest.mark.parametrize(
    ("slugs", "message"),
    [
        (["test-cpu", "test-case"], "doesn't say whether"),  # test-cpu: box contents unknown
        (["test-boxed-cpu", "test-cooler"], "not both"),
    ],
)
def test_bad_stock_cooler_choices_are_422(client, slugs, message):
    response = client.post("/analyze", json={"part_slugs": slugs, "stock_cooler": True})
    assert response.status_code == 422
    assert message in response.json()["detail"]


def test_recommend_picks_a_build_from_the_catalog(client):
    response = client.post("/recommend", json={"use_case": "everyday", "level": "entry"})

    assert response.status_code == 200
    body = response.json()
    assert body["found"] is True
    assert {p["slug"] for p in body["picks"]} >= set(body["part_slugs"])
    assert body["report"]["counts"]["error"] == 0
    # Every pick can be opened in the builder: the slugs are real parts.
    analyzed = client.post(
        "/analyze", json={"part_slugs": body["part_slugs"], "stock_cooler": body["stock_cooler"]}
    )
    assert analyzed.status_code == 200


@pytest.mark.parametrize(
    "answers",
    [
        {"use_case": "everyday", "level": "budget"},  # levels, not money
        {"use_case": "everyday", "level": "entry", "price_inr": 80000},
        {"use_case": "everyday", "level": "entry", "storage_gb": 10},
    ],
)
def test_recommend_rejects_answers_it_does_not_take(client, answers):
    assert client.post("/recommend", json=answers).status_code == 422
