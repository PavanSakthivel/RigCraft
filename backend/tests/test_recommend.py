"""The "Help me choose" recommender: made-up parts for its rules, real parts for its promises."""

import itertools

import pytest

from app.advisor.recommend import recommend
from app.catalog import load_catalog
from app.schemas.analysis import Verdict
from app.schemas.parts import PartRecord
from app.schemas.recommend import CaseSize, Cooling, Level, RecommendIn, UseCase

SPECS = {
    "cpu": {
        "socket": "AM5",
        "tdp_w": 65,
        "memory_types_supported": ["ddr5"],
        "performance_tier": 2,
    },
    "motherboard": {
        "socket": "AM5",
        "chipset": "B650",
        "form_factor": "atx",
        "memory_type": "ddr5",
        "ram_slots": 4,
        "m2_slots": 2,
    },
    "ram": {"memory_type": "ddr5", "modules_count": 2, "capacity_gb": 32, "speed_mts": 6000},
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
        "supported_sockets": ["AM5", "AM4", "LGA1700"],
        "height_mm": 150,
    },
    "psu": {
        "wattage_w": 750,
        "form_factor": "atx",
        "length_mm": 150,
        "atx_version": "3.1",
        "has_native_12v2x6": True,
    },
    "case": {
        "supported_form_factors": ["atx", "micro_atx", "mini_itx"],
        "max_gpu_length_mm": 350,
        "max_cooler_height_mm": 170,
        "max_psu_length_mm": 200,
        "supported_psu_form_factors": ["atx"],
        "front_radiator_sizes_mm": [240, 360],
        "top_radiator_sizes_mm": [240],
    },
}


def part(category, slug, brand="Example", **specs):
    return PartRecord.model_validate(
        {
            "slug": slug,
            "category": category,
            "brand": brand,
            "model": slug,
            "spec_source_url": f"https://example.com/{slug}",
            "manual_url": "https://example.com/manual",
            "spec_status": "unverified",
            "specs": SPECS[category] | specs,
        }
    )


BOXED = {"cooler_included": True, "included_cooler": "Box Cooler", "included_cooler_height_mm": 50}
CATALOG = [
    part("cpu", "amd-cpu", "AMD"),
    part("cpu", "intel-cpu", "Intel", socket="LGA1700", performance_tier=1, **BOXED),
    part("motherboard", "am5-board"),
    part(
        "motherboard", "intel-board", socket="LGA1700", memory_type="ddr4", form_factor="micro_atx"
    ),
    part("ram", "ddr5-kit"),
    part("ram", "ddr4-kit", memory_type="ddr4", capacity_gb=16, speed_mts=3200),
    part("gpu", "nvidia-card"),
    part("gpu", "amd-card", gpu_maker="amd", performance_tier=2),
    part("cooler", "air-cooler"),
    part("cooler", "liquid-cooler", cooler_type="aio", height_mm=None, radiator_size_mm=240),
    part("case", "tower"),
    part("case", "itx-box", supported_form_factors=["mini_itx"], max_cooler_height_mm=67),
    part("psu", "atx-psu"),
    part("storage", "nvme-1tb"),
]


def answers(**changes):
    return RecommendIn(**({"use_case": "gaming_1440p", "level": "mid"} | changes))


def picked(result):
    return {p.category.value: p.slug for p in result.picks}


def test_a_full_build_with_a_reason_for_every_part():
    result = recommend(CATALOG, answers())

    assert result.found
    assert result.report.counts[Verdict.ERROR] == 0
    assert [p.category.value for p in result.picks] == [
        "cpu", "case", "motherboard", "cooler", "gpu", "ram", "psu", "storage",
    ]  # fmt: skip
    assert all(p.reason for p in result.picks)
    assert result.part_slugs == [p.slug for p in result.picks]
    assert result.workload == "gaming_1440p"
    assert result.unmet == []


def test_same_answers_give_the_same_build():
    assert recommend(CATALOG, answers()) == recommend(list(reversed(CATALOG)), answers())


def test_stock_cooling_picks_a_cpu_whose_box_has_a_cooler():
    result = recommend(CATALOG, answers(cooling="stock"))

    assert picked(result)["cpu"] == "intel-cpu"
    assert result.stock_cooler is True
    assert picked(result)["cooler"] == "intel-cpu--stock-cooler"
    assert "intel-cpu--stock-cooler" not in result.part_slugs  # the builder adds it
    assert "Box Cooler in the box" in result.picks[0].reason


def test_a_preference_that_cannot_be_met_is_said_plainly():
    # AMD's CPU here has no cooler in the box, so stock cooling has to go.
    result = recommend(CATALOG, answers(cpu_brand="amd", cooling="stock"))

    assert picked(result)["cpu"] == "amd-cpu"
    assert result.stock_cooler is False
    assert result.unmet == [
        "You asked for the stock cooler from the CPU box, but no build in the catalog works "
        "with that and your other answers, so this one uses an air cooler."
    ]


def test_brand_preferences_are_kept_when_the_catalog_allows():
    assert picked(recommend(CATALOG, answers(gpu_brand="amd")))["gpu"] == "amd-card"
    missing = recommend(CATALOG, answers(gpu_brand="intel"))
    assert picked(missing)["gpu"] == "nvidia-card"
    assert "You asked for a Intel graphics card" not in missing.unmet[0]
    assert missing.unmet[0].startswith("You asked for an Intel graphics card")


def test_case_size_is_dropped_only_when_nothing_fits_it():
    # No Mini-ITX board in this catalog.
    result = recommend(CATALOG, answers(case_size="small"))

    assert picked(result)["case"] == "tower"
    assert "small (Mini-ITX) case" in result.unmet[0]


def test_tier_targets_and_shortfalls_are_explained():
    result = recommend(CATALOG, answers(use_case="gaming_4k", level="entry"))

    assert any("raised" in note for note in result.notes)
    assert any("reaches tier 4" in note for note in result.notes)


def test_fewer_unknowns_beat_a_closer_size_match():
    # The smaller PSU doesn't publish its length, so its fit can't be checked.
    catalog = CATALOG + [part("psu", "small-psu", wattage_w=650, length_mm=None)]
    assert picked(recommend(catalog, answers()))["psu"] == "atx-psu"


def test_no_build_is_reported_honestly():
    result = recommend([p for p in CATALOG if p.category != "psu"], answers())

    assert result.found is False
    assert result.picks == []
    assert "no combination" in result.message


def test_everyday_use_has_no_workload_guide():
    assert recommend(CATALOG, answers(use_case="everyday")).workload is None


REAL = load_catalog()


@pytest.mark.parametrize("use_case", list(UseCase))
def test_real_catalog_never_recommends_an_error(use_case):
    statuses = {p.slug: p.spec_status for p in REAL}
    for level, case_size, cooling in itertools.product(Level, CaseSize, Cooling):
        result = recommend(
            REAL, RecommendIn(use_case=use_case, level=level, case_size=case_size, cooling=cooling)
        )
        assert result.found
        assert result.report.counts[Verdict.ERROR] == 0
        assert all(
            p.spec_status == statuses[p.slug.removesuffix("--stock-cooler")] for p in result.picks
        )


def test_real_catalog_text_has_no_prices_percentages_or_frame_rates():
    result = recommend(REAL, RecommendIn(use_case="gaming_4k", level="high"))
    text = " ".join(
        [result.message, *result.notes, *result.unmet, *(p.reason for p in result.picks)]
    )

    for banned in ("%", "fps", "FPS", "₹", "Rs", "INR", "price"):
        assert banned not in text


def test_within_a_tier_mid_builds_take_ddr5_platforms_and_entry_builds_ddr4():
    catalog = [
        *CATALOG,
        part("cpu", "am4-cpu", "AMD", socket="AM4", memory_types_supported=["ddr4"]),
        part("motherboard", "am4-board", socket="AM4", chipset="B550", memory_type="ddr4"),
    ]
    mid = picked(recommend(catalog, answers(level="mid", cpu_brand="amd")))
    entry = picked(recommend(catalog, answers(level="entry", cpu_brand="amd")))

    assert mid["cpu"] == "amd-cpu"  # AM5, takes DDR5
    assert entry["cpu"] == "am4-cpu"
    assert entry["motherboard"] == "am4-board"
