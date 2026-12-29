"""Tests for the engine itself, using made-up parts and checks (no real fit rules yet)."""

import pytest

from app.rules.engine import Build, Outcome, check, run_checks
from app.schemas.analysis import RadiatorPosition, Verdict
from app.schemas.parts import CaseSpecs, Category, CoolerType, PartRecord

SPECS = {
    "gpu": {
        "length_mm": 300,
        "width_mm": 120,
        "slot_thickness": 2.5,
        "tbp_w": 250,
        "power_connector_type": "8pin",
        "recommended_psu_w": 650,
        "gpu_maker": "nvidia",
        "vram_gb": 12,
        "performance_tier": 3,
    },
    "case": {
        "supported_form_factors": ["atx"],
        "max_gpu_length_mm": 350,
        "max_cooler_height_mm": 170,
        "max_psu_length_mm": 200,
        "supported_psu_form_factors": ["atx"],
        "front_radiator_sizes_mm": [],
        "top_radiator_sizes_mm": [240],
    },
    "cooler": {"cooler_type": "air", "supported_sockets": ["am5"], "height_mm": 155},
    "storage": {"interface": "nvme", "form_factor": "m2_2280", "capacity_gb": 1000},
}


def part(category, slug=None, **spec_changes):
    return PartRecord.model_validate(
        {
            "slug": slug or f"example-{category}",
            "category": category,
            "brand": "Example",
            "model": f"Test {category}",
            "spec_source_url": f"https://example.com/{category}",
            "manual_url": f"https://example.com/{category}/manual",
            "spec_status": "unverified",
            "specs": SPECS[category] | spec_changes,
        }
    )


def always_pass(specs):
    return Outcome(Verdict.PASS, "ok")


def must_not_run(specs):
    raise AssertionError("the check ran although it should not have")


@check(id="gpu-length", title="GPU length", needs=["gpu.length_mm", "case.max_gpu_length_mm"])
def gpu_length(specs):
    gpu, limit = specs["gpu.length_mm"], specs["case.max_gpu_length_mm"]
    verdict = Verdict.PASS if gpu <= limit else Verdict.ERROR
    return Outcome(verdict, "compared", math=f"{gpu:g} mm vs {limit:g} mm")


def only_result(report):
    [result] = report.results
    return result


def test_pass_reports_math_fields_and_links():
    report = run_checks(Build([part("gpu"), part("case")]), [gpu_length])

    result = only_result(report)
    assert result.check_id == "gpu-length"
    assert result.verdict is Verdict.PASS
    assert result.math == "300 mm vs 350 mm"
    assert result.fields_used == ["gpu.length_mm", "case.max_gpu_length_mm"]
    assert result.missing_fields == []
    assert [link.slug for link in result.links] == ["example-gpu", "example-case"]
    assert str(result.links[1].manual_url) == "https://example.com/case/manual"
    assert report.compatible


def test_error_makes_the_build_incompatible():
    report = run_checks(Build([part("gpu", length_mm=360), part("case")]), [gpu_length])

    assert only_result(report).verdict is Verdict.ERROR
    assert not report.compatible


def test_missing_spec_is_unknown_and_the_check_never_runs():
    needs = ["gpu.length_mm", "case.front_rad_max_thickness_mm"]
    item = check(id="x", title="X", needs=needs)(must_not_run)

    report = run_checks(Build([part("gpu"), part("case")]), [item])

    result = only_result(report)
    assert result.verdict is Verdict.UNKNOWN
    assert result.missing_fields == ["case.front_rad_max_thickness_mm"]
    assert result.fields_used == ["gpu.length_mm"]
    assert not report.compatible


def test_case_with_every_optional_spec_empty_never_passes():
    optional = [name for name, info in CaseSpecs.model_fields.items() if not info.is_required()]
    checks = [check(id=n, title=n, needs=[f"case.{n}"])(must_not_run) for n in optional]

    report = run_checks(Build([part("case")]), checks)

    assert len(report.results) == len(optional) > 0
    assert all(result.verdict is Verdict.UNKNOWN for result in report.results)
    assert not report.compatible


def test_part_not_chosen_yet_is_unknown_not_a_catalog_gap():
    report = run_checks(Build([part("gpu")]), [gpu_length])

    result = only_result(report)
    assert result.verdict is Verdict.UNKNOWN
    assert result.missing_parts == [Category.CASE]
    assert result.missing_fields == []


def test_empty_list_is_a_published_value_not_a_missing_one():
    item = check(id="x", title="X", needs=["case.front_radiator_sizes_mm"])(always_pass)

    result = only_result(run_checks(Build([part("case")]), [item]))

    assert result.verdict is Verdict.PASS
    assert result.fields_used == ["case.front_radiator_sizes_mm"]


def test_missing_optional_spec_is_left_to_the_check_and_still_listed():
    seen = {}

    def estimate(specs):
        seen.update(specs)
        return Outcome(Verdict.WARNING, "Verify in manual", math="300 + 55 = 355 mm")

    optional = "case.max_gpu_length_with_front_rad_mm"
    item = check(id="x", title="X", needs=["gpu.length_mm"], optional=[optional])(estimate)

    report = run_checks(Build([part("gpu"), part("case")]), [item])

    assert seen == {"gpu.length_mm": 300, optional: None}  # declared fields and nothing else
    assert only_result(report).verdict is Verdict.WARNING
    assert only_result(report).missing_fields == [optional]
    assert not report.compatible


def test_check_that_does_not_apply_is_listed_and_does_not_block():
    radiator = check(
        id="radiator",
        title="Radiator",
        needs=["cooler.radiator_size_mm"],
        applies_if={"cooler.cooler_type": CoolerType.AIO},
    )(must_not_run)

    report = run_checks(Build([part("cooler"), part("gpu"), part("case")]), [radiator, gpu_length])

    [skipped] = report.not_applicable
    assert skipped.check_id == "radiator"
    assert "air" in skipped.reason
    assert report.compatible


def test_missing_spec_never_makes_a_check_not_applicable():
    item = check(
        id="x",
        title="X",
        needs=["gpu.length_mm"],
        applies_if={"case.max_gpu_length_includes_front_fans": True},
    )(must_not_run)

    report = run_checks(Build([part("gpu"), part("case")]), [item])

    assert report.not_applicable == []
    assert only_result(report).verdict is Verdict.UNKNOWN


def test_several_drives_give_one_value_each():
    seen = {}

    def record(specs):
        seen.update(specs)
        return Outcome(Verdict.PASS, "ok")

    item = check(id="x", title="X", needs=["storage.capacity_gb"])(record)
    drives = [part("storage", "drive-a"), part("storage", "drive-b", capacity_gb=2000)]

    run_checks(Build(drives), [item])

    assert seen == {"storage.capacity_gb": [1000, 2000]}


def test_one_drive_without_the_spec_is_enough_for_unknown():
    item = check(id="x", title="X", needs=["storage.pcie_gen"])(must_not_run)
    drives = [part("storage", "drive-a", pcie_gen=4), part("storage", "drive-b")]

    assert only_result(run_checks(Build(drives), [item])).verdict is Verdict.UNKNOWN


def test_build_rejects_two_parts_of_the_same_kind():
    with pytest.raises(ValueError, match="only have one gpu"):
        Build([part("gpu", "gpu-a"), part("gpu", "gpu-b")])


@pytest.mark.parametrize(
    ("options", "problem"),
    [
        ({"needs": ["gpu.lenght_mm"]}, "no spec 'lenght_mm'"),
        ({"needs": ["monitor.size"]}, "no part category 'monitor'"),
        ({"needs": []}, "must declare the fields it needs"),
        (
            {"needs": ["gpu.length_mm"], "applies_if": {"storage.interface": "sata"}},
            "category with one part",
        ),
    ],
)
def test_badly_declared_checks_fail_straight_away(options, problem):
    with pytest.raises(ValueError, match=problem):
        check(id="x", title="X", **options)(always_pass)


def test_no_checks_run_is_not_compatible():
    assert not run_checks(Build([]), []).compatible


def test_report_counts_survive_conversion_to_json():
    report = run_checks(Build([part("gpu")]), [gpu_length])

    data = report.model_dump(mode="json")

    assert data["counts"] == {"error": 0, "warning": 0, "unknown": 1, "pass": 0}
    assert data["compatible"] is False


def test_build_allows_multiple_storage_and_handles_empty_lookups():
    build = Build([part("storage", "drive-1"), part("storage", "drive-2")])
    assert len(build.parts_in(Category.STORAGE)) == 2
    assert Build([]).parts_in(Category.GPU) == []
    assert Build([], RadiatorPosition.TOP).value("build.radiator_position") is RadiatorPosition.TOP


@pytest.mark.parametrize(
    ("options", "problem"),
    [
        ({"needs": ["gpu.length_mm"], "optional": ["case.no_such_spec"]}, "no spec"),
        ({"needs": ["gpu.length_mm"], "applies_if": {"cooler.no_such": 1}}, "no spec"),
    ],
)
def test_check_rejects_typos_in_optional_and_applies_if(options, problem):
    with pytest.raises(ValueError, match=problem):
        check(id="x", title="X", **options)(always_pass)


def test_check_accepts_build_choice_in_applies_if():
    item = check(
        id="x",
        title="X",
        needs=["gpu.length_mm"],
        applies_if={"build.radiator_position": RadiatorPosition.FRONT},
    )(always_pass)

    assert item.applies_if == {"build.radiator_position": RadiatorPosition.FRONT}


def test_check_fields_deduplicates_preserving_applies_if_first():
    item = check(
        id="x",
        title="X",
        needs=["gpu.length_mm", "cooler.cooler_type"],
        applies_if={"cooler.cooler_type": CoolerType.AIR},
    )(always_pass)

    assert item.fields == ["cooler.cooler_type", "gpu.length_mm"]


def test_run_checks_preserves_order():
    first = check(id="first", title="First", needs=["gpu.length_mm"])(always_pass)
    second = check(id="second", title="Second", needs=["case.max_gpu_length_mm"])(always_pass)

    report = run_checks(Build([part("gpu"), part("case")]), [second, first])

    assert [r.check_id for r in report.results] == ["second", "first"]


def test_build_choice_missing_vs_unpublished_spec():
    choice_only = check(id="c", title="C", needs=["gpu.length_mm", "build.radiator_position"])(
        must_not_run
    )
    res_choice = only_result(run_checks(Build([part("gpu")]), [choice_only]))
    assert res_choice.verdict is Verdict.UNKNOWN
    assert res_choice.message.startswith("Still to decide")
    assert res_choice.missing_choices == ["build.radiator_position"]
    assert res_choice.missing_fields == []

    both = check(
        id="b",
        title="B",
        needs=["case.front_rad_max_thickness_mm", "build.radiator_position"],
    )(must_not_run)
    res_both = only_result(run_checks(Build([part("case")]), [both]))
    assert res_both.verdict is Verdict.UNKNOWN
    assert res_both.message.startswith("Not published")


def test_missing_parts_preserves_declared_order():
    item = check(
        id="m",
        title="M",
        needs=["gpu.length_mm", "case.max_gpu_length_mm", "cooler.height_mm"],
    )(must_not_run)

    result = only_result(run_checks(Build([]), [item]))

    assert result.missing_parts == [Category.GPU, Category.CASE, Category.COOLER]


def test_skipped_reason_includes_actual_value():
    item = check(
        id="s",
        title="S",
        needs=["cooler.radiator_size_mm"],
        applies_if={"cooler.cooler_type": CoolerType.AIO},
    )(must_not_run)

    report = run_checks(Build([part("cooler")]), [item])

    assert "here it is air" in report.not_applicable[0].reason


def test_warning_blocks_compatible_and_empty_counts_are_zero():
    warn = check(id="w", title="W", needs=["gpu.length_mm"])(
        lambda _specs: Outcome(Verdict.WARNING, "careful")
    )
    assert run_checks(Build([part("gpu")]), [warn]).compatible is False
    assert run_checks(Build([]), []).counts == {
        Verdict.ERROR: 0,
        Verdict.WARNING: 0,
        Verdict.UNKNOWN: 0,
        Verdict.PASS: 0,
    }


def test_applies_if_skips_when_other_needed_part_is_absent():
    item = check(
        id="s",
        title="S",
        needs=["case.max_cooler_height_mm"],
        applies_if={"cooler.cooler_type": CoolerType.AIO},
    )(must_not_run)

    report = run_checks(Build([part("cooler")]), [item])

    assert report.results == []
    assert [s.check_id for s in report.not_applicable] == ["s"]
