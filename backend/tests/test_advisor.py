"""The setup advisor: PSU and UPS sizing, airflow checklist, workload guide, presets."""

import pytest
from pydantic import ValidationError

from app.advisor.airflow import airflow_checklist
from app.advisor.presets import available_presets, load_presets
from app.advisor.sizing import size_psu, size_ups
from app.advisor.workload import workload_guide
from app.catalog import load_catalog
from app.rules import CHECKS
from app.rules.engine import Build, run_checks
from app.schemas.advisor import PowerAdvice, Preset
from app.schemas.analysis import RadiatorPosition, Verdict
from app.schemas.builds import Workload
from app.schemas.parts import Category, PartRecord, SpecStatus

FILLER = {
    "cpu": {
        "socket": "AM5",
        "tdp_w": 65,
        "memory_types_supported": ["ddr5"],
        "performance_tier": 2,
    },
    "gpu": {
        "length_mm": 229,
        "width_mm": 120,
        "slot_thickness": 2.5,
        "tbp_w": 180,
        "power_connector_type": "8pin",
        "recommended_psu_w": 550,
        "gpu_maker": "nvidia",
        "vram_gb": 16,
        "performance_tier": 2,
    },
    "psu": {
        "wattage_w": 750,
        "form_factor": "atx",
        "length_mm": 140,
        "atx_version": "3.1",
        "has_native_12v2x6": True,
    },
}


def part(category, **specs):
    return PartRecord.model_validate(
        {
            "slug": f"example-{category}",
            "category": category,
            "brand": "Example",
            "model": f"Test {category}",
            "spec_source_url": "https://example.com/made-up",
            "manual_url": "https://example.com/manual",
            "spec_status": "unverified",
            "specs": FILLER[category] | specs,
        }
    )


# PSU sizing ---------------------------------------------------------------------------


def test_psu_size_without_published_peak_uses_the_gpu_recommendation_as_a_floor():
    """Ryzen 5 7600-like: 65 W TDP, no PPT; 180 W card, maker recommends 550 W."""
    advice = size_psu(Build([part("cpu"), part("gpu")]))

    assert (advice.steady_low_w, advice.steady_high_w) == (305, 348)
    assert advice.suggested_psu_w_atx3 == 550  # 348 x 1.2 = 417.6, but 550 recommended
    assert advice.suggested_psu_w_atx2 == 550  # 348 x 1.35 = 469.8
    assert "peak power isn't published" in advice.method


def test_psu_size_with_published_peak_follows_the_headroom_alone():
    """i9-14900K (253 W) with an RTX 4090 (450 W): 783 W high end."""
    advice = size_psu(
        Build([part("cpu", max_turbo_power_w=253), part("gpu", tbp_w=450, recommended_psu_w=850)])
    )

    assert advice.steady_high_w == 783
    assert advice.suggested_psu_w_atx3 == 950  # 783 x 1.2 = 939.6 -> next 50 W
    assert advice.suggested_psu_w_atx2 == 1100  # 783 x 1.35 = 1057.05
    assert "783 W x 1.2 = 939.6 W" in advice.method


def test_psu_size_needs_a_cpu_and_a_gpu():
    advice = size_psu(Build([part("cpu")]))

    assert advice.verdict is Verdict.UNKNOWN
    assert advice.missing_parts == [Category.GPU]
    assert advice.suggested_psu_w_atx3 is None


def test_12v2x6_card_on_a_psu_without_the_cable_gets_an_adapter_note():
    gpu = part("gpu", power_connector_type="12v2x6")

    no_psu = size_psu(Build([part("cpu"), gpu]))
    without = size_psu(Build([part("cpu"), gpu, part("psu", has_native_12v2x6=False)]))
    native = size_psu(Build([part("cpu"), gpu, part("psu")]))

    assert len(no_psu.notes) == 1 and "native 12V-2x6 cable" in no_psu.notes[0]
    assert len(without.notes) == 1 and "adapter" in without.notes[0]
    assert native.notes == []


# UPS sizing ---------------------------------------------------------------------------


def test_ups_size_follows_the_plan_formula_and_shows_it():
    power = size_psu(Build([part("cpu"), part("gpu")]))  # 348 W high end

    ups = size_ups(power, monitor_w=30)

    # (348 + 30) / 0.6 x 1.25 = 787.5 -> 788 VA; 378 x 1.25 = 472.5 -> 473 W
    assert (ups.load_w, ups.min_va, ups.min_w) == (378, 788, 473)
    assert ups.method.startswith("(348 W PC + 30 W monitor) / 0.6 power factor x 1.25 margin")
    assert "pure sine wave" in ups.waveform


def test_ups_settings_can_be_changed_and_are_shown():
    power = size_psu(Build([part("cpu"), part("gpu")]))

    ups = size_ups(power, monitor_w=30, power_factor=0.7, runtime_margin=1.5)

    assert ups.min_va == 810  # 378 / 0.7 x 1.5
    assert (ups.power_factor, ups.runtime_margin) == (0.7, 1.5)


def test_ups_rounding_avoids_binary_float_off_by_one():
    """300 / 0.6 x 1.2 is exactly 600, and 100 x 1.1 is exactly 110 (float gives .0000000000001)."""
    power_300 = PowerAdvice(verdict=Verdict.PASS, message="ok", steady_high_w=300)
    ups_va = size_ups(power_300, monitor_w=0, power_factor=0.6, runtime_margin=1.2)
    assert ups_va.min_va == 600

    power_100 = PowerAdvice(verdict=Verdict.PASS, message="ok", steady_high_w=100)
    ups_w = size_ups(power_100, monitor_w=0, power_factor=0.6, runtime_margin=1.1)
    assert ups_w.min_w == 110


def test_ups_without_monitor_watts_asks_for_them_instead_of_guessing():
    ups = size_ups(size_psu(Build([part("cpu"), part("gpu")])), monitor_w=None)

    assert ups.verdict is Verdict.UNKNOWN
    assert ups.missing_inputs == ["monitor_w"]
    assert ups.min_va is None


def test_ups_without_a_power_estimate_is_unknown():
    ups = size_ups(size_psu(Build([part("cpu")])), monitor_w=30)

    assert ups.verdict is Verdict.UNKNOWN
    assert ups.missing_parts == [Category.GPU]


def test_psu_check_and_advisor_share_one_estimate():
    """Both read app.advisor.power, so the numbers can't drift apart."""
    import importlib

    from app.advisor import power

    rule_module = importlib.import_module("app.rules.psu_wattage")
    assert rule_module.HEADROOM is power.HEADROOM
    assert rule_module.estimate_load is power.estimate_load


# Airflow checklist --------------------------------------------------------------------

FILLER |= {
    "case": {
        "supported_form_factors": ["atx"],
        "max_gpu_length_mm": 392,
        "max_cooler_height_mm": 180.5,
        "max_psu_length_mm": 220,
        "supported_psu_form_factors": ["atx"],
        "front_radiator_sizes_mm": [240, 280, 360],
        "top_radiator_sizes_mm": [240],
    },
    "cooler": {"cooler_type": "air", "supported_sockets": ["AM5"], "height_mm": 155},
}


def aio(**specs):
    return part(
        "cooler", **({"cooler_type": "aio", "height_mm": None, "radiator_size_mm": 360} | specs)
    )


def topics(items):
    return {item.topic: item for item in items}


def test_checklist_without_a_case_asks_for_one():
    [item] = airflow_checklist(Build([part("cooler")]))

    assert item.verdict is Verdict.UNKNOWN


def test_air_cooler_shows_its_clearance():
    items = topics(airflow_checklist(Build([part("case"), part("cooler")])))

    assert items["Cooler height"].verdict is Verdict.PASS
    assert items["Cooler height"].message.startswith("25.5 mm to spare")


def test_too_tall_air_cooler_is_an_error():
    items = topics(
        airflow_checklist(Build([part("case", max_cooler_height_mm=150), part("cooler")]))
    )

    assert items["Cooler height"].verdict is Verdict.ERROR


def test_aio_without_a_position_lists_where_it_fits():
    items = topics(airflow_checklist(Build([part("case"), aio()])))

    assert items["Radiator mount"].verdict is Verdict.UNKNOWN
    assert "fits at the front" in items["Radiator mount"].message
    assert "Radiator thickness" not in items


def test_aio_at_a_mount_that_is_too_small_is_an_error_and_says_where_it_fits():
    items = topics(airflow_checklist(Build([part("case"), aio()], RadiatorPosition.TOP)))

    assert items["Radiator mount"].verdict is Verdict.ERROR
    assert "it fits at the front" in items["Radiator mount"].message


def test_aio_that_fits_nowhere_is_an_error():
    items = topics(airflow_checklist(Build([part("case"), aio(radiator_size_mm=420)])))

    assert items["Radiator mount"].verdict is Verdict.ERROR


def test_radiator_thickness_unknown_when_the_case_limit_is_unpublished():
    cooler = aio(radiator_thickness_mm=27, fan_thickness_mm=25)

    items = topics(airflow_checklist(Build([part("case"), cooler], RadiatorPosition.FRONT)))

    assert items["Radiator mount"].verdict is Verdict.PASS
    assert items["Radiator thickness"].verdict is Verdict.UNKNOWN
    assert items["Radiator thickness"].missing_fields == ["case.front_rad_max_thickness_mm"]


@pytest.mark.parametrize(("limit", "verdict"), [(52, Verdict.PASS), (51, Verdict.ERROR)])
def test_radiator_thickness_against_a_published_limit(limit, verdict):
    case = part("case", front_rad_max_thickness_mm=limit)
    cooler = aio(radiator_thickness_mm=27, fan_thickness_mm=25)

    items = topics(airflow_checklist(Build([case, cooler], RadiatorPosition.FRONT)))

    assert items["Radiator thickness"].verdict is verdict
    assert "= 52 mm" in items["Radiator thickness"].message


def test_included_fans_come_from_the_case_or_are_unknown():
    with_fans = topics(airflow_checklist(Build([part("case", included_fans_summary="3 x 120 mm")])))
    without = topics(airflow_checklist(Build([part("case")])))

    assert with_fans["Included fans"].verdict is Verdict.PASS
    assert without["Included fans"].missing_fields == ["case.included_fans_summary"]


def test_fan_balance_is_unknown_and_points_to_the_manual():
    items = topics(airflow_checklist(Build([part("case")])))

    assert items["Intake and exhaust balance"].verdict is Verdict.UNKNOWN
    assert "https://example.com/manual" in items["Intake and exhaust balance"].message


# Workload guide -----------------------------------------------------------------------

FILLER |= {"ram": {"memory_type": "ddr5", "modules_count": 2, "capacity_gb": 32, "speed_mts": 6000}}


def lines(guide):
    return {line.what: line for line in guide.lines}


def test_guide_for_1080p_with_a_mid_build_meets_every_minimum():
    guide = workload_guide(Build([part("cpu"), part("gpu"), part("ram")]), Workload.GAMING_1080P)

    assert guide.workload == "1080p gaming"
    assert all(line.verdict is Verdict.PASS for line in guide.lines)
    assert guide.balance is None
    assert "Rough guide" in guide.label


def test_below_a_rough_minimum_is_a_warning_with_both_numbers():
    guide = workload_guide(Build([part("cpu"), part("gpu"), part("ram")]), Workload.GAMING_4K)

    gpu = lines(guide)["GPU tier"]
    assert gpu.verdict is Verdict.WARNING
    assert (gpu.have, gpu.rough_minimum) == (2, 4)
    assert gpu.message == "2, below the rough minimum of 4."


def test_missing_parts_are_unknown_not_below():
    guide = workload_guide(Build([part("cpu")]), Workload.LOCAL_AI)

    assert lines(guide)["CPU tier"].verdict is Verdict.PASS
    assert lines(guide)["VRAM"].verdict is Verdict.UNKNOWN
    assert lines(guide)["RAM"].message == "Choose a RAM kit."


@pytest.mark.parametrize(
    ("cpu_tier", "gpu_tier", "says"),
    [(1, 3, "CPU is well below"), (4, 2, "graphics card is well below"), (2, 3, None)],
)
def test_balance_note_only_for_a_big_tier_gap(cpu_tier, gpu_tier, says):
    build = Build([part("cpu", performance_tier=cpu_tier), part("gpu", performance_tier=gpu_tier)])

    guide = workload_guide(build, Workload.GAMING_1440P)

    assert (guide.balance is None) if says is None else (says in guide.balance)


def test_no_workload_chosen_asks_for_one():
    guide = workload_guide(Build([part("cpu")]), None)

    assert guide.lines == []
    assert guide.message == "Choose what the PC is mainly for."


def test_every_workload_has_minimums_and_no_percentages_anywhere():
    for workload in Workload:
        guide = workload_guide(Build([part("cpu"), part("gpu"), part("ram")]), workload)
        text = " ".join([guide.label, guide.balance or ""] + [x.message for x in guide.lines])
        assert "%" not in text and "fps" not in text.lower()


# Presets ------------------------------------------------------------------------------

CATALOG = {record.slug: record for record in load_catalog()}
PRESETS = load_presets()


def test_presets_use_only_catalog_parts():
    assert PRESETS
    for preset in PRESETS:
        assert [s for s in preset.part_slugs if s not in CATALOG] == [], preset.slug
    assert len({p.slug for p in PRESETS}) == len(PRESETS)


@pytest.mark.parametrize("preset", PRESETS, ids=lambda p: p.slug)
def test_every_preset_passes_all_checks_and_its_workload_guide(preset):
    build = Build([CATALOG[s] for s in preset.part_slugs], preset.radiator_position)

    report = run_checks(build, CHECKS)
    guide = workload_guide(build, preset.workload)

    assert report.compatible, [r.check_id for r in report.results if r.verdict is not Verdict.PASS]
    assert all(line.verdict is Verdict.PASS for line in guide.lines)


def test_presets_stay_hidden_until_every_part_is_verified():
    statuses = {slug: record.spec_status for slug, record in CATALOG.items()}

    result = available_presets(PRESETS, statuses)

    assert result.presets == []  # every catalog part is unverified today
    assert {h.slug for h in result.hidden} == {p.slug for p in PRESETS}
    assert "Not available yet" in result.pricing


def test_a_preset_shows_once_its_parts_are_verified():
    preset = PRESETS[0]
    statuses = {slug: SpecStatus.VERIFIED for slug in preset.part_slugs}

    result = available_presets([preset], statuses)

    assert result.presets == [preset]
    assert result.hidden == []


def test_one_unverified_part_hides_the_preset_and_is_named():
    preset = PRESETS[0]
    statuses = {slug: SpecStatus.VERIFIED for slug in preset.part_slugs}
    statuses[preset.part_slugs[0]] = SpecStatus.UNVERIFIED

    [hidden] = available_presets([preset], statuses).hidden

    assert hidden.unverified_parts == [preset.part_slugs[0]]


def test_preset_validation_and_unverified_deduplication():
    with pytest.raises(ValidationError):
        Preset(
            slug="empty",
            name="Empty",
            workload=Workload.GAMING_1080P,
            description="No parts",
            part_slugs=[],
        )

    dup = Preset(
        slug="two-drives",
        name="Two drives",
        workload=Workload.GAMING_1080P,
        description="Two identical SSDs",
        part_slugs=["ssd-a", "ssd-a"],
    )
    [hidden] = available_presets([dup], {"ssd-a": SpecStatus.UNVERIFIED}).hidden
    assert hidden.unverified_parts == ["ssd-a"]


def test_lancool_216_preset_passes_top_radiator_thickness():
    preset = next(p for p in PRESETS if p.slug == "am5-1080p-high-refresh-aio")
    build = Build([CATALOG[s] for s in preset.part_slugs], preset.radiator_position)

    items = topics(airflow_checklist(build))

    assert items["Radiator thickness"].verdict is Verdict.PASS
    assert "= 52 mm, within the 63 mm top limit." in items["Radiator thickness"].message
