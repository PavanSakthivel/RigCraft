"""Tests for the real compatibility checks.

Every case in FIT_FAILURES uses figures read from the maker's own page on 2026-12-19, and
that page is the part's spec_source_url. Only the specs named in the case are real: the
rest of each part comes from FILLER. The other tests use made-up parts to probe the logic.
"""

import pytest

from app.rules import CHECKS
from app.rules.engine import Build, run_check, run_checks
from app.schemas.analysis import RadiatorPosition, SkippedCheck, Verdict
from app.schemas.parts import PartRecord

FILLER = {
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
    "ram": {"memory_type": "ddr5", "modules_count": 2, "capacity_gb": 32, "speed_mts": 6000},
    "gpu": {
        "length_mm": 280,
        "width_mm": 120,
        "slot_thickness": 2.5,
        "tbp_w": 220,
        "power_connector_type": "8pin",
        "recommended_psu_w": 650,
        "vram_gb": 12,
        "performance_tier": 3,
    },
    "cooler": {"cooler_type": "air", "supported_sockets": ["AM5"], "height_mm": 150},
    "psu": {
        "wattage_w": 750,
        "length_mm": 150,
        "atx_version": "3.1",
        "has_native_12v2x6": True,
    },
    "case": {
        "supported_form_factors": ["atx", "micro_atx", "mini_itx"],
        "max_gpu_length_mm": 350,
        "max_cooler_height_mm": 170,
        "max_psu_length_mm": 200,
        "front_radiator_sizes_mm": [240, 280, 360],
        "top_radiator_sizes_mm": [240],
    },
}

NR200 = "https://www.coolermaster.com/en-global/products/masterbox-nr200.html"
NORTH = "https://www.fractal-design.com/products/cases/north/north/"
I9_14900K = (
    "https://www.intel.com/content/www/us/en/products/sku/236773/"
    "intel-core-i9-processor-14900k-36m-cache-up-to-6-00-ghz/specifications.html"
)
TUF_B650_PLUS = (
    "https://www.asus.com/motherboards-components/motherboards/tuf-gaming/"
    "tuf-gaming-b650-plus/techspec/"
)
VENGEANCE_DDR4 = (
    "https://www.corsair.com/us/en/p/memory/cmk16gx4m2b3200c16/vengeance-lpx-16gb-2-x-8gb-"
    "ddr4-dram-3200mhz-c16-memory-kit-black-cmk16gx4m2b3200c16"
)
STRIX_4090 = (
    "https://rog.asus.com/graphics-cards/graphics-cards/rog-strix/"
    "rog-strix-rtx4090-o24g-gaming-model/spec/"
)
RTX_4090 = "https://www.nvidia.com/en-us/geforce/graphics-cards/40-series/rtx-4090/"
TUF_4070_TI_SUPER = (
    "https://www.asus.com/motherboards-components/graphics-cards/tuf-gaming/"
    "tuf-rtx4070tis-o16g-gaming/techspec/"
)
AK620 = (
    "https://www.deepcool.com/products/Cooling/cpuaircoolers/"
    "AK620-High-Performance-CPU-Cooler-1700-AM5/2021/13067.shtml"
)
H150I = (
    "https://www.corsair.com/us/en/p/cpu-coolers/cw-9060070-ww/"
    "icue-h150i-elite-capellix-xt-liquid-cpu-cooler-cw-9060070-ww"
)
AX1600I = (
    "https://www.corsair.com/us/en/p/psu/cp-9020087-na/"
    "ax1600i-digital-atx-power-supply-1600-watt-fully-modular-psu-cp-9020087-na"
)
RM750E = (
    "https://www.corsair.com/us/en/p/psu/cp-9020262-na/"
    "rm750e-fully-modular-low-noise-atx-power-supply-cp-9020262-na"
)

BY_ID = {item.id: item for item in CHECKS}
FRONT, TOP = RadiatorPosition.FRONT, RadiatorPosition.TOP


def part(category, source="https://example.com/made-up", **specs):
    return PartRecord.model_validate(
        {
            "slug": f"example-{category}",
            "category": category,
            "brand": "Example",
            "model": f"Test {category}",
            "spec_source_url": source,
            "manual_url": "https://example.com/manual",
            "spec_status": "unverified",
            "specs": FILLER[category] | specs,
        }
    )


def aio(source="https://example.com/made-up", **specs):
    defaults = {"cooler_type": "aio", "height_mm": None, "radiator_size_mm": 360}
    return part("cooler", source, **(defaults | specs))


def run(check_id, *parts, position=None):
    return run_check(Build(parts, position), BY_ID[check_id])


def full_build(**replacements):
    parts = {category: part(category) for category in FILLER} | replacements
    return list(parts.values())


# (check, parts, radiator position, text the message or math must contain)
FIT_FAILURES = [
    pytest.param(
        "cpu-socket",
        [
            part("cpu", I9_14900K, socket="FCLGA1700"),
            part("motherboard", TUF_B650_PLUS, socket="AM5"),
        ],
        None,
        "needs socket FCLGA1700",
        id="intel-cpu-on-am5-board",
    ),
    pytest.param(
        "memory-type",
        [
            part("ram", VENGEANCE_DDR4, memory_type="ddr4"),
            part("motherboard", TUF_B650_PLUS, memory_type="ddr5"),
        ],
        None,
        "RAM is DDR4",
        id="ddr4-kit-on-ddr5-board",
    ),
    pytest.param(
        "board-form-factor",
        [
            part("motherboard", TUF_B650_PLUS, form_factor="atx"),
            part("case", NR200, supported_form_factors=["mini_itx"]),  # it also takes Mini-DTX
        ],
        None,
        "only takes Mini-ITX",
        id="atx-board-in-mini-itx-case",
    ),
    pytest.param(
        "gpu-length",
        [part("gpu", STRIX_4090, length_mm=357.6), part("case", NORTH, max_gpu_length_mm=355)],
        None,
        "357.6 mm graphics card vs 355 mm limit",
        id="strix-4090-in-north",
    ),
    pytest.param(
        "gpu-length-front-radiator",
        [
            part("gpu", TUF_4070_TI_SUPER, length_mm=305),
            part(
                "case", NORTH, max_gpu_length_mm=355, max_gpu_length_with_front_rad_mm=300
            ),  # published for a 360 mm radiator
            aio(H150I, radiator_size_mm=360),
        ],
        FRONT,
        "305 mm graphics card vs 300 mm limit",
        id="tuf-4070-ti-super-behind-front-radiator-in-north",
    ),
    pytest.param(
        "cooler-height",
        [part("cooler", AK620, height_mm=160), part("case", NR200, max_cooler_height_mm=155)],
        None,
        "160 mm CPU cooler vs 155 mm limit",
        id="ak620-in-nr200",
    ),
    pytest.param(
        "radiator-size",
        [
            aio(H150I, radiator_size_mm=360),
            part(
                "case",
                NORTH,
                front_radiator_sizes_mm=[120, 140, 240, 280, 360],
                top_radiator_sizes_mm=[120, 240],
            ),
        ],
        TOP,
        "only takes 120, 240 mm",
        id="360-aio-on-top-of-north",
    ),
    pytest.param(
        "psu-length",
        [part("psu", AX1600I, length_mm=200), part("case", NR200, max_psu_length_mm=130)],
        None,
        "200 mm power supply vs 130 mm limit",
        id="ax1600i-in-nr200",
    ),
    pytest.param(
        "psu-wattage",
        [
            part("cpu", I9_14900K, tdp_w=125, max_turbo_power_w=253),
            part("gpu", RTX_4090, tbp_w=450, recommended_psu_w=850),
            part("psu", RM750E, wattage_w=750, atx_version="3.1"),
        ],
        None,
        "= 763-783 W steady",
        id="14900k-and-4090-on-750w",
    ),
]


@pytest.mark.parametrize(("check_id", "parts", "position", "expected"), FIT_FAILURES)
def test_real_parts_that_do_not_fit(check_id, parts, position, expected):
    result = run(check_id, *parts, position=position)

    assert result.verdict is Verdict.ERROR
    assert expected in f"{result.message} {result.math}"
    # Every part in a failure case must cite a real page, and the result must link to it.
    assert len(result.links) == len(parts)
    assert all("example.com" not in str(link.spec_source_url) for link in result.links)


def test_every_check_has_a_cited_failure_case():
    assert {case.values[0] for case in FIT_FAILURES} == set(BY_ID)
    assert len(BY_ID) == len(CHECKS)  # no two checks share an id


@pytest.mark.parametrize(
    ("parts", "position"),
    [
        (full_build(), None),
        (full_build(cooler=aio(radiator_size_mm=240)), TOP),
        (
            full_build(cooler=aio(), case=part("case", max_gpu_length_with_front_rad_mm=300)),
            FRONT,
        ),
    ],
    ids=["air", "top-aio", "front-aio-with-published-limit"],
)
def test_builds_that_fit_are_compatible(parts, position):
    report = run_checks(Build(parts, position), CHECKS)

    assert [r for r in report.results if r.verdict is not Verdict.PASS] == []
    assert report.compatible
    assert len(report.results) + len(report.not_applicable) == len(CHECKS)


def test_exactly_at_the_limit_fits():
    result = run("gpu-length", part("gpu", length_mm=350), part("case", max_gpu_length_mm=350))

    assert result.verdict is Verdict.PASS


def test_intels_fclga_name_matches_a_boards_lga_name():
    result = run(
        "cpu-socket", part("cpu", socket="FCLGA1700"), part("motherboard", socket="LGA 1700")
    )

    assert result.verdict is Verdict.PASS


@pytest.mark.parametrize("position", [FRONT, TOP, None])
def test_missing_info_about_an_aio_build_blocks_compatible(position):
    """Front: no published limit. None: position not chosen. Top needs no optional spec."""
    parts = full_build(cooler=aio(radiator_size_mm=240))

    report = run_checks(Build(parts, position), CHECKS)

    assert report.compatible is (position is TOP)


def test_front_radiator_without_any_thickness_is_unknown():
    result = run("gpu-length-front-radiator", part("gpu"), part("case"), aio(), position=FRONT)

    assert result.verdict is Verdict.UNKNOWN
    assert "cooler.radiator_thickness_mm" in result.missing_fields


@pytest.mark.parametrize(
    ("gpu_mm", "includes_fans", "math", "guess"),
    [
        (290, None, "350 mm limit - 30 mm radiator - 25 mm fans = 295 mm", "should fit"),
        (310, False, "350 mm limit - 30 mm radiator - 25 mm fans = 295 mm", "probably won't fit"),
        (310, True, "350 mm limit - 30 mm radiator = 320 mm", "should fit"),
    ],
)
def test_front_radiator_estimate_is_a_warning_with_its_math(gpu_mm, includes_fans, math, guess):
    result = run(
        "gpu-length-front-radiator",
        part("gpu", length_mm=gpu_mm),
        part("case", max_gpu_length_includes_front_fans=includes_fans),
        aio(radiator_thickness_mm=30, fan_thickness_mm=25),
        position=FRONT,
    )

    assert result.verdict is Verdict.WARNING
    assert math in result.math
    assert guess in result.message


def test_front_radiator_estimate_compared_with_fractals_published_figure():
    """Fractal publishes 355 mm, or 300 mm with a 360 mm front radiator (NORTH).

    With a common 30 mm radiator and 25 mm fans the estimate is also 300 mm: gap 0 mm.
    If the 355 mm were treated as already counting fans it would be 325 mm, 25 mm too
    generous, which is why fans are subtracted unless the maker says otherwise.
    """
    result = run(
        "gpu-length-front-radiator",
        part("gpu"),
        part("case", NORTH, max_gpu_length_mm=355),
        aio(radiator_thickness_mm=30, fan_thickness_mm=25),
        position=FRONT,
    )

    assert "= 300 mm" in result.math


def test_radiator_position_not_chosen_is_unknown_but_not_a_catalog_gap():
    result = run("radiator-size", aio(), part("case"))

    assert result.verdict is Verdict.UNKNOWN
    assert result.missing_choices == ["build.radiator_position"]
    assert result.missing_fields == []


def test_case_without_radiator_mounts_is_an_error():
    result = run("radiator-size", aio(), part("case", top_radiator_sizes_mm=[]), position=TOP)

    assert result.verdict is Verdict.ERROR
    assert "no radiator at the top" in result.message


@pytest.mark.parametrize("check_id", ["radiator-size", "gpu-length-front-radiator"])
def test_radiator_checks_do_not_apply_to_air_coolers(check_id):
    result = run(check_id, part("cooler"), part("case"), part("gpu"))

    assert isinstance(result, SkippedCheck)


def test_cooler_height_does_not_apply_to_aios():
    assert isinstance(run("cooler-height", aio(), part("case")), SkippedCheck)


@pytest.mark.parametrize(
    ("psu_w", "atx", "verdict"),
    [
        # CPU 100 W + GPU 300 W + 60-80 W = 460-480 W steady.
        (450, "3.1", Verdict.ERROR),
        (460, "3.1", Verdict.WARNING),  # covers only the low end of the estimate
        (575, "3.1", Verdict.WARNING),
        (576, "3.1", Verdict.PASS),  # 480 x 1.2
        (576, "2.x", Verdict.WARNING),
        (650, "2.x", Verdict.PASS),  # 480 x 1.35 = 648
    ],
)
def test_psu_wattage_thresholds(psu_w, atx, verdict):
    result = run(
        "psu-wattage",
        part("cpu", tdp_w=65, max_turbo_power_w=100),
        part("gpu", tbp_w=300),
        part("psu", wattage_w=psu_w, atx_version=atx),
    )

    assert result.verdict is verdict
    assert "recommends 650 W" in result.math


def test_psu_wattage_says_so_when_it_falls_back_to_tdp():
    result = run("psu-wattage", part("cpu", tdp_w=105), part("gpu"), part("psu"))

    assert "105 W CPU (TDP, no turbo figure published)" in result.math
    assert result.missing_fields == ["cpu.max_turbo_power_w"]
