"""Tests for the real compatibility checks.

Every case in FIT_FAILURES uses figures read from the maker's own page on 2026-12-19, and
that page is the part's spec_source_url. Only the specs named in the case are real: the
rest of each part comes from FILLER. The other tests use made-up parts to probe the logic.
"""

import pytest

from app.rules import CHECKS
from app.rules.engine import Build, run_check, run_checks
from app.schemas.analysis import RadiatorPosition, SkippedCheck, Verdict
from app.schemas.parts import Category, PartRecord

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
        "length_mm": 150,
        "atx_version": "3.1",
        "has_native_12v2x6": True,
        "form_factor": "atx",
    },
    "case": {
        "supported_form_factors": ["atx", "micro_atx", "mini_itx"],
        "max_gpu_length_mm": 350,
        "max_cooler_height_mm": 170,
        "max_psu_length_mm": 200,
        "supported_psu_form_factors": ["atx"],
        "front_radiator_sizes_mm": [240, 280, 360],
        "top_radiator_sizes_mm": [240],
        "front_rad_max_thickness_mm": 60,
        "top_rad_max_thickness_mm": 55,
    },
}

NR200 = "https://www.coolermaster.com/en-global/products/masterbox-nr200.html"
NORTH = "https://www.fractal-design.com/products/cases/north/north/"
NR200P_V2 = "https://www.coolermaster.com/en-global/products/masterbox-nr200p-v2.html"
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

THREADRIPPER_7960X = (
    "https://www.amd.com/en/support/downloads/drivers.html/processors/ryzen-threadripper/"
    "ryzen-threadripper-7000-series/amd-ryzen-threadripper-7960x.html"
)
AK400 = (
    "https://www.deepcool.com/products/Cooling/cpuaircoolers/"
    "AK400-Performance-CPU-Cooler-1700-AM5/2021/15222.shtml"
)
VENGEANCE_DDR5_4X16 = (
    "https://www.corsair.com/us/en/p/memory/cmk64gx5m4b6000c36/vengeance-64gb-4x16gb-ddr5-"
    "dram-6000mt-s-cl36-memory-kit-black-cmk64gx5m4b6000c36"
)
STRIX_B650E_I = (
    "https://rog.asus.com/motherboards/rog-strix/rog-strix-b650e-i-gaming-wifi-model/spec/"
)
B550M_PRO4 = "https://www.asrock.com/mb/AMD/B550M%20Pro4/index.asp#Specification"
EVO_990_PLUS = (
    "https://download.semiconductor.samsung.com/resources/data-sheet/"
    "samsung_nvme_ssd_990_evo_plus_datasheet_rev.1.0_10139908980019.pdf"
)
EVO_870 = (
    "https://www.samsung.com/us/computing/memory-storage/solid-state-drives/"
    "870-evo-sata-2-5-ssd-1tb-mz-77e1t0b-am/"
)
# Corsair's table of module heights: VENGEANCE RGB DDR5 (CMH) is 44 mm tall.
CORSAIR_RAM_HEIGHTS = (
    "https://help.corsair.com/hc/en-us/articles/34381966388881-RAM-Memory-Module-Dimensions"
)
LF3_PRO_240 = "https://www.arctic.de/en/Liquid-Freezer-III-Pro-240/ACFRE00178A"
H5_FLOW_2024 = "https://support.nzxt.com/hc/en-us/articles/40225168535451-H5-Flow-2024-Specs"
PRIME_5080 = (
    "https://www.asus.com/motherboards-components/graphics-cards/prime/prime-rtx5080-o16g/techspec/"
)
CX650 = (
    "https://www.corsair.com/us/en/p/psu/cp-9020278-na/"
    "cx-series-cx650-650-watt-80-plus-bronze-atx-power-supply-cp-9020278-na"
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
    defaults = {
        "cooler_type": "aio",
        "height_mm": None,
        "ram_clearance_mm": None,
        "radiator_size_mm": 360,
    }
    return part("cooler", source, **(defaults | specs))


# An AIO whose maker publishes its thickness, so the radiator-thickness check can run.
THICKNESS = {"radiator_thickness_mm": 27, "fan_thickness_mm": 25}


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
        "psu-form-factor",
        [
            part("psu", RM750E, form_factor="atx"),
            part("case", NR200P_V2, supported_psu_form_factors=["sfx", "sfx_l"]),
        ],
        None,
        "takes SFX, SFX-L power supplies; this one is ATX",
        id="rm750e-in-nr200p-v2",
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
    pytest.param(
        "cooler-socket",
        [
            part("cpu", THREADRIPPER_7960X, socket="sTR5"),
            part("cooler", AK400, supported_sockets=["LGA1851", "LGA1700", "AM5", "AM4"]),
        ],
        None,
        "uses socket sTR5",
        id="ak400-on-threadripper",
    ),
    pytest.param(
        "ram-slots",
        [
            part("ram", VENGEANCE_DDR5_4X16, modules_count=4),
            part("motherboard", STRIX_B650E_I, ram_slots=2),
        ],
        None,
        "4 sticks vs 2 slots",
        id="four-sticks-on-mini-itx-board",
    ),
    pytest.param(
        "m2-slots",
        [
            part("storage", EVO_990_PLUS),
            part("storage", EVO_990_PLUS),
            part("storage", EVO_990_PLUS),
            part("motherboard", B550M_PRO4, m2_slots=2),
        ],
        None,
        "3 M.2 drives vs 2 M.2 slots",
        id="three-990-evo-plus-on-b550m-pro4",
    ),
    pytest.param(
        "ram-height",
        [
            part("ram", CORSAIR_RAM_HEIGHTS, module_height_mm=44),
            part("cooler", AK620, height_mm=160, ram_clearance_mm=43),
        ],
        None,
        "44 mm RAM vs 43 mm clearance",
        id="vengeance-rgb-under-ak620",
    ),
    pytest.param(
        "radiator-thickness",
        [
            aio(LF3_PRO_240, radiator_size_mm=240, radiator_thickness_mm=38, fan_thickness_mm=25),
            part("case", H5_FLOW_2024, top_rad_max_thickness_mm=55),
        ],
        TOP,
        "38 mm radiator + 25 mm fans = 63 mm radiator with its fans vs 55 mm limit",
        id="liquid-freezer-iii-pro-240-on-top-of-h5-flow",
    ),
]

# Checks whose worst verdict is a Warning: they need a cited case too.
WARNING_CASES = [
    pytest.param(
        "gpu-power",
        [
            part("gpu", PRIME_5080, power_connector_type="12v2x6"),
            part("psu", CX650, has_native_12v2x6=False),
        ],
        None,
        "adapter that comes with the card",
        id="prime-5080-on-cx650",
    ),
    pytest.param(
        "m2-sata-sharing",
        [
            part("storage", EVO_990_PLUS),
            part("storage", EVO_870, interface="sata", form_factor="2.5in", pcie_gen=None),
            part(
                "motherboard",
                B550M_PRO4,
                m2_shares_sata=True,
                m2_sata_sharing_notes="M2_2 and SATA3_5_6 share lanes. If either one of them is "
                "in use, the other one will be disabled.",
            ),
        ],
        None,
        "M2_2 and SATA3_5_6 share lanes",
        id="990-evo-plus-and-870-evo-on-b550m-pro4",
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


@pytest.mark.parametrize(("check_id", "parts", "position", "expected"), WARNING_CASES)
def test_real_parts_that_need_a_warning(check_id, parts, position, expected):
    result = run(check_id, *parts, position=position)

    assert result.verdict is Verdict.WARNING
    assert expected in result.message
    assert len(result.links) == len(parts)
    assert all("example.com" not in str(link.spec_source_url) for link in result.links)


def test_every_check_has_a_cited_failure_case():
    cases = [case.values[0] for case in [*FIT_FAILURES, *WARNING_CASES]]
    assert sorted(cases) == sorted(BY_ID)  # one each
    assert len(BY_ID) == len(CHECKS)  # no two checks share an id


@pytest.mark.parametrize(
    ("parts", "position"),
    [
        (full_build(), None),
        (full_build(cooler=aio(radiator_size_mm=240, **THICKNESS)), TOP),
        (
            full_build(
                cooler=aio(**THICKNESS), case=part("case", max_gpu_length_with_front_rad_mm=300)
            ),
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
    """Front: no published GPU limit with a radiator, so only an estimate. None: position
    not chosen. Top: every spec the radiator checks need is published."""
    parts = full_build(cooler=aio(radiator_size_mm=240, **THICKNESS))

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

    assert "105-142 W CPU (estimated from 105 W TDP; peak power not published)" in result.math
    assert result.missing_fields == ["cpu.max_turbo_power_w"]


# Ryzen 5 7600 (65 W TDP, no PPT published) with an RTX 5060 Ti class card (180 W,
# maker recommends 550 W): 305-348 W steady, x 1.2 = 418 W.
@pytest.mark.parametrize(
    ("psu_w", "verdict", "says"),
    [
        (300, Verdict.ERROR, "below the estimated steady load of 305 W"),  # TDP only
        (305, Verdict.WARNING, "about 550 W would be safer"),
        (417, Verdict.WARNING, "about 550 W would be safer"),
        (450, Verdict.WARNING, "the GPU maker recommends 550 W"),
        (549, Verdict.WARNING, "the GPU maker recommends 550 W"),
        (550, Verdict.PASS, "covers the estimated load"),
    ],
)
def test_psu_wattage_is_cautious_when_cpu_peak_power_is_unpublished(psu_w, verdict, says):
    result = run(
        "psu-wattage",
        part("cpu", tdp_w=65),
        part("gpu", tbp_w=180, recommended_psu_w=550),
        part("psu", wattage_w=psu_w, atx_version="3.1"),
    )

    assert result.verdict is verdict
    assert says in result.message
    assert "= 305-348 W steady; x 1.2 headroom = 418 W" in result.math


def test_published_peak_power_ignores_the_gpu_recommendation():
    """With a real CPU ceiling, RigCraft's own headroom decides, as before."""
    result = run(
        "psu-wattage",
        part("cpu", tdp_w=65, max_turbo_power_w=100),
        part("gpu", tbp_w=180, recommended_psu_w=550),
        part("psu", wattage_w=450, atx_version="3.1"),  # 100 + 180 + 80 = 360 x 1.2 = 432
    )

    assert result.verdict is Verdict.PASS


@pytest.mark.parametrize(
    ("cpu_socket", "board_socket", "verdict"),
    [
        ("AM4", "AM5", Verdict.ERROR),
        ("LGA1700", "LGA1851", Verdict.ERROR),
        ("am5", "AM5", Verdict.PASS),
    ],
)
def test_cpu_socket_matching_and_normalisation(cpu_socket, board_socket, verdict):
    result = run(
        "cpu-socket",
        part("cpu", socket=cpu_socket),
        part("motherboard", socket=board_socket),
    )

    assert result.verdict is verdict


def test_memory_type_ddr4_pass():
    result = run(
        "memory-type",
        part("ram", memory_type="ddr4"),
        part("motherboard", memory_type="ddr4"),
    )

    assert result.verdict is Verdict.PASS
    assert "both DDR4" in result.message


def test_board_form_factor_supported_and_unsupported():
    pass_result = run(
        "board-form-factor",
        part("motherboard", form_factor="micro_atx"),
        part("case", supported_form_factors=["atx", "micro_atx"]),
    )
    assert pass_result.verdict is Verdict.PASS

    err_result = run(
        "board-form-factor",
        part("motherboard", form_factor="mini_itx"),
        part("case", supported_form_factors=["atx", "micro_atx"]),
    )
    assert err_result.verdict is Verdict.ERROR
    assert "ATX, micro-ATX" in err_result.message


@pytest.mark.parametrize(
    ("check_id", "part_cat", "part_field", "case_field", "limit"),
    [
        ("gpu-length", "gpu", "length_mm", "max_gpu_length_mm", 350),
        ("cooler-height", "cooler", "height_mm", "max_cooler_height_mm", 170),
        ("psu-length", "psu", "length_mm", "max_psu_length_mm", 200),
    ],
)
@pytest.mark.parametrize("delta", [-1, 0, 0.5], ids=["under", "exact", "over-0.5"])
def test_limit_boundaries(check_id, part_cat, part_field, case_field, limit, delta):
    result = run(
        check_id,
        part(part_cat, **{part_field: limit + delta}),
        part("case", **{case_field: limit}),
    )

    if delta <= 0:
        assert result.verdict is Verdict.PASS
    else:
        assert result.verdict is Verdict.ERROR
        assert "0.5 mm too big" in result.message


def test_radiator_size_additional_cases():
    assert (
        run("radiator-size", aio(radiator_size_mm=240), part("case"), position=TOP).verdict
        is Verdict.PASS
    )
    assert (
        run("radiator-size", aio(radiator_size_mm=360), part("case"), position=FRONT).verdict
        is Verdict.PASS
    )

    too_big = run("radiator-size", aio(radiator_size_mm=420), part("case"), position=FRONT)
    assert too_big.verdict is Verdict.ERROR
    assert "only takes 240, 280, 360 mm" in too_big.message

    no_front = run(
        "radiator-size",
        aio(radiator_size_mm=240),
        part("case", front_radiator_sizes_mm=[]),
        position=FRONT,
    )
    assert no_front.verdict is Verdict.ERROR
    assert "no radiator at the front" in no_front.message


def test_gpu_length_front_radiator_edge_cases():
    skipped = run("gpu-length-front-radiator", part("gpu"), part("case"), aio(), position=TOP)
    assert isinstance(skipped, SkippedCheck)

    no_pos = run("gpu-length-front-radiator", part("gpu"), part("case"), aio(), position=None)
    assert no_pos.verdict is Verdict.UNKNOWN
    assert no_pos.missing_choices == ["build.radiator_position"]
    assert "build.radiator_position" not in no_pos.missing_fields

    published_wins = run(
        "gpu-length-front-radiator",
        part("gpu", length_mm=290),
        part("case", max_gpu_length_with_front_rad_mm=300),
        aio(radiator_thickness_mm=30, fan_thickness_mm=25),
        position=FRONT,
    )
    assert published_wins.verdict is Verdict.PASS
    assert published_wins.math == "290 mm graphics card vs 300 mm limit"

    fans_included = run(
        "gpu-length-front-radiator",
        part("gpu", length_mm=300),
        part("case", max_gpu_length_includes_front_fans=True),
        aio(radiator_thickness_mm=30),
        position=FRONT,
    )
    assert fans_included.verdict is Verdict.WARNING
    assert "= 320 mm" in fans_included.math

    missing_fan_thickness = run(
        "gpu-length-front-radiator",
        part("gpu", length_mm=290),
        part("case"),
        aio(radiator_thickness_mm=30),
        position=FRONT,
    )
    assert missing_fan_thickness.verdict is Verdict.UNKNOWN

    exact_estimate = run(
        "gpu-length-front-radiator",
        part("gpu", length_mm=295),
        part("case"),
        aio(radiator_thickness_mm=30, fan_thickness_mm=25),
        position=FRONT,
    )
    assert exact_estimate.verdict is Verdict.WARNING
    assert "should fit" in exact_estimate.message


def test_psu_wattage_additional_cases():
    no_turbo = run(
        "psu-wattage",
        part("cpu", tdp_w=65),
        part("gpu", tbp_w=300),
        part("psu"),
    )
    assert "= 425-468 W steady" in no_turbo.math  # high end: 65 W TDP x 1.35 = 88 W

    atx30_pass = run(
        "psu-wattage",
        part("cpu", tdp_w=65, max_turbo_power_w=100),
        part("gpu", tbp_w=300),
        part("psu", wattage_w=576, atx_version="3.0"),
    )
    assert atx30_pass.verdict is Verdict.PASS

    atx30_warn = run(
        "psu-wattage",
        part("cpu", tdp_w=65, max_turbo_power_w=100),
        part("gpu", tbp_w=300),
        part("psu", wattage_w=575, atx_version="3.0"),
    )
    assert atx30_warn.verdict is Verdict.WARNING

    missing_gpu = run("psu-wattage", part("cpu"), part("psu"))
    assert missing_gpu.verdict is Verdict.UNKNOWN
    assert missing_gpu.missing_parts == [Category.GPU]

    full = run("psu-wattage", part("cpu"), part("gpu"), part("psu"))
    assert [link.slug for link in full.links] == ["example-cpu", "example-gpu", "example-psu"]


def test_empty_build_returns_all_unknown():
    report = run_checks(Build([]), CHECKS)

    assert len(report.results) == len(CHECKS) == 17
    assert all(r.verdict is Verdict.UNKNOWN for r in report.results)
    assert report.compatible is False
    assert report.not_applicable == []


def test_applies_if_skips_even_when_other_parts_are_missing():
    assert isinstance(run("cooler-height", aio()), SkippedCheck)
    assert isinstance(run("radiator-size", part("cooler")), SkippedCheck)
    assert isinstance(run("gpu-length-front-radiator", aio(), position=TOP), SkippedCheck)

    front_missing = run("gpu-length-front-radiator", aio(), position=FRONT)
    assert front_missing.verdict is Verdict.UNKNOWN
    assert front_missing.missing_parts == [Category.GPU, Category.CASE]


# The CPU's boxed cooler stands in for a cooler part.
WRAITH = {"cooler_included": True, "included_cooler": "AMD Wraith Stealth"}
RM1 = {
    "cooler_included": True,
    "included_cooler": "Intel Laminar RM1",
    "included_cooler_height_mm": 47,
    "included_cooler_source_url": "https://www.intel.com/content/www/us/en/support/articles/"
    "000089190/processors/intel-core-processors.html",
}


def test_stock_cooler_with_published_height_is_checked_against_the_case():
    cpu = part("cpu", socket="LGA1700", **RM1).model_copy(update={"brand": "Intel"})
    build = Build([cpu, part("case", max_cooler_height_mm=67)], stock_cooler=True)
    result = run_check(build, BY_ID["cooler-height"])

    assert result.verdict is Verdict.PASS
    assert result.math == "47 mm CPU cooler vs 67 mm limit"
    cooler = build.parts_in(Category.COOLER)[0]
    assert cooler.slug == "example-cpu--stock-cooler"
    assert f"{cooler.brand} {cooler.model}" == (
        "Intel Laminar RM1 (stock cooler, in the Test cpu box)"
    )
    assert str(result.links[0].spec_source_url).startswith("https://www.intel.com/")


def test_stock_cooler_without_published_height_is_unknown_with_a_plain_reason():
    build = Build([part("cpu", **WRAITH), part("case")], stock_cooler=True)
    result = run_check(build, BY_ID["cooler-height"])

    assert result.verdict is Verdict.UNKNOWN
    assert result.missing_fields == ["cooler.height_mm"]
    assert "Example doesn't publish the height of the AMD Wraith Stealth" in result.message


def test_stock_cooler_never_passes_the_whole_build_without_its_height():
    parts = {category: part(category) for category in FILLER if category != "cooler"}
    parts["cpu"] = part("cpu", **WRAITH)
    report = run_checks(Build(parts.values(), stock_cooler=True), CHECKS)

    unknown = [r for r in report.results if r.verdict is Verdict.UNKNOWN]
    assert report.compatible is False
    assert [r.check_id for r in unknown] == ["cooler-height", "ram-height"]
    assert all("doesn't publish" in r.message for r in unknown)


@pytest.mark.parametrize(
    ("parts", "message"),
    [
        ([part("cpu", **WRAITH), part("cooler")], "not both"),
        ([part("case")], "choose a CPU first"),
        ([part("cpu", cooler_included=False)], "doesn't come with a cooler"),
        ([part("cpu")], "doesn't say whether"),
    ],
)
def test_stock_cooler_needs_a_cpu_that_has_one_and_no_other_cooler(parts, message):
    with pytest.raises(ValueError, match=message):
        Build(parts, stock_cooler=True)


def test_cooler_socket_matches_names_written_differently():
    result = run(
        "cooler-socket",
        part("cpu", socket="FCLGA1700"),
        part("cooler", supported_sockets=["LGA 1700"]),
    )
    assert result.verdict is Verdict.PASS


def test_stock_cooler_always_fits_its_own_cpu():
    result = run_check(Build([part("cpu", **WRAITH)], stock_cooler=True), BY_ID["cooler-socket"])
    assert result.verdict is Verdict.PASS


@pytest.mark.parametrize(("sticks", "verdict"), [(4, Verdict.PASS), (6, Verdict.ERROR)])
def test_ram_slots_exactly_full_fits(sticks, verdict):
    result = run("ram-slots", part("ram", modules_count=sticks), part("motherboard", ram_slots=4))
    assert result.verdict is verdict


def test_m2_slots_count_only_m2_drives():
    sata = part("storage", interface="sata", form_factor="2.5in", pcie_gen=None)
    drives = [part("storage"), part("storage"), sata, sata]
    result = run("m2-slots", *drives, part("motherboard", m2_slots=2))
    assert result.verdict is Verdict.PASS
    assert result.math == "2 M.2 drives vs 2 M.2 slots"


def test_storage_checks_wait_for_a_drive():
    result = run("m2-slots", part("motherboard"))
    assert result.verdict is Verdict.UNKNOWN
    assert result.missing_parts == [Category.STORAGE]


SATA_DRIVE = {"interface": "sata", "form_factor": "2.5in", "pcie_gen": None}


@pytest.mark.parametrize(
    ("drives", "board", "verdict"),
    [
        ([{}], {}, Verdict.PASS),  # only M.2: nothing to share with
        ([SATA_DRIVE, SATA_DRIVE], {}, Verdict.PASS),
        ([{}, SATA_DRIVE], {}, Verdict.UNKNOWN),  # not looked up
        ([{}, SATA_DRIVE], {"m2_shares_sata": False}, Verdict.PASS),
        ([{}, SATA_DRIVE], {"m2_shares_sata": True}, Verdict.WARNING),
    ],
    ids=["m2-only", "sata-only", "not-looked-up", "maker-lists-none", "shares-without-note"],
)
def test_m2_sata_sharing(drives, board, verdict):
    storage = [part("storage", **d) for d in drives]
    result = run("m2-sata-sharing", *storage, part("motherboard", **board))
    assert result.verdict is verdict


def test_sharing_note_needs_the_flag():
    with pytest.raises(ValueError, match="m2_shares_sata"):
        part("motherboard", m2_sata_sharing_notes="M2_2 shares with SATA5")


@pytest.mark.parametrize(
    ("connector", "native", "verdict"),
    [
        ("none", False, Verdict.PASS),
        ("8pin", False, Verdict.PASS),
        ("12v2x6", True, Verdict.PASS),
        ("12v2x6", False, Verdict.WARNING),
    ],
)
def test_gpu_power(connector, native, verdict):
    result = run(
        "gpu-power",
        part("gpu", power_connector_type=connector),
        part("psu", has_native_12v2x6=native),
    )
    assert result.verdict is verdict


@pytest.mark.parametrize(("position", "limit"), [(TOP, 52), (FRONT, 60)])
def test_radiator_thickness_exactly_at_the_limit_fits(position, limit):
    case = part("case", top_rad_max_thickness_mm=limit, front_rad_max_thickness_mm=limit)
    result = run("radiator-thickness", aio(**THICKNESS), case, position=position)
    assert result.verdict is Verdict.PASS
    assert (
        result.math
        == f"27 mm radiator + 25 mm fans = 52 mm radiator with its fans vs {limit} mm limit"
    )


def test_radiator_thickness_is_unknown_when_the_case_doesnt_publish_it():
    case = part("case", top_rad_max_thickness_mm=None)
    result = run("radiator-thickness", aio(**THICKNESS), case, position=TOP)
    assert result.verdict is Verdict.UNKNOWN
    assert "case.top_rad_max_thickness_mm" in result.message


def test_radiator_thickness_waits_for_the_position():
    result = run("radiator-thickness", aio(**THICKNESS), part("case"), position=None)
    assert result.verdict is Verdict.UNKNOWN
    assert result.missing_choices == ["build.radiator_position"]


@pytest.mark.parametrize(
    ("check_id", "cooler"),
    [("radiator-thickness", part("cooler")), ("ram-height", aio())],
)
def test_cooler_type_decides_which_clearance_checks_apply(check_id, cooler):
    result = run(check_id, cooler, part("case"), part("ram"))
    assert isinstance(result, SkippedCheck)


def test_ram_height_is_unknown_when_the_cooler_maker_doesnt_publish_clearance():
    result = run("ram-height", part("ram"), part("cooler", ram_clearance_mm=None))
    assert result.verdict is Verdict.UNKNOWN
    assert result.missing_fields == ["cooler.ram_clearance_mm"]
