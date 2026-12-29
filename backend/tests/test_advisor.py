"""The setup advisor: PSU and UPS sizing, airflow checklist, workload guide, presets."""

from app.advisor.sizing import size_psu, size_ups
from app.rules.engine import Build
from app.schemas.analysis import Verdict
from app.schemas.parts import Category, PartRecord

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
        "vram_gb": 16,
        "performance_tier": 2,
    },
    "psu": {"wattage_w": 750, "length_mm": 140, "atx_version": "3.1", "has_native_12v2x6": True},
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

    without = size_psu(Build([part("cpu"), gpu, part("psu", has_native_12v2x6=False)]))
    native = size_psu(Build([part("cpu"), gpu, part("psu")]))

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
