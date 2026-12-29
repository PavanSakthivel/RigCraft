import pytest
import yaml

from app.catalog import CatalogError, load_catalog
from app.schemas.parts import CaseSpecs, Category


def example_gpu(**changes):
    part = {
        "slug": "example-gpu",
        "category": "gpu",
        "brand": "Example",
        "model": "Test GPU",
        "spec_source_url": "https://example.com/gpu",
        "spec_status": "unverified",
        "specs": {
            "length_mm": 300,
            "width_mm": 120,
            "slot_thickness": 2.5,
            "tbp_w": 220,
            "power_connector_type": "8pin",
            "recommended_psu_w": 650,
            "gpu_maker": "nvidia",
            "vram_gb": 12,
            "performance_tier": 3,
        },
    }
    part.update(changes)
    return part


def write_part(directory, part, filename=None):
    folder = directory / part["category"]
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{filename or part['slug']}.yaml"
    path.write_text(yaml.safe_dump(part), encoding="utf-8")


def problems_for(directory):
    with pytest.raises(CatalogError) as caught:
        load_catalog(directory)
    return "\n".join(caught.value.problems)


def test_valid_part_loads_with_typed_specs(tmp_path):
    write_part(tmp_path, example_gpu())

    [part] = load_catalog(tmp_path)

    assert part.category is Category.GPU
    assert part.specs.length_mm == 300


def test_misspelled_spec_field_is_rejected(tmp_path):
    gpu = example_gpu()
    gpu["specs"]["lenght_mm"] = gpu["specs"].pop("length_mm")
    write_part(tmp_path, gpu)

    problems = problems_for(tmp_path)

    assert "specs.lenght_mm: Extra inputs are not permitted" in problems
    assert "specs.length_mm: Field required" in problems


def test_air_cooler_without_height_is_rejected(tmp_path):
    cooler = {
        "slug": "example-cooler",
        "category": "cooler",
        "brand": "Example",
        "model": "Test Tower",
        "spec_source_url": "https://example.com/cooler",
        "manual_url": "https://example.com/cooler.pdf",
        "spec_status": "unverified",
        "specs": {"cooler_type": "air", "supported_sockets": ["AM5"]},
    }
    write_part(tmp_path, cooler)

    assert "air coolers need height" in problems_for(tmp_path)


def test_case_without_manual_is_rejected(tmp_path):
    case = {
        "slug": "example-case",
        "category": "case",
        "brand": "Example",
        "model": "Test Case",
        "spec_source_url": "https://example.com/case",
        "spec_status": "unverified",
        "specs": {
            "supported_form_factors": ["atx", "micro_atx"],
            "max_gpu_length_mm": 360,
            "max_cooler_height_mm": 165,
            "max_psu_length_mm": 180,
            "supported_psu_form_factors": ["atx"],
            "front_radiator_sizes_mm": [240, 360],
            "top_radiator_sizes_mm": [240],
        },
    }
    write_part(tmp_path, case)

    assert "case parts need manual_url" in problems_for(tmp_path)


def test_unpublished_optional_spec_stays_empty(tmp_path):
    case = {
        "slug": "example-case",
        "category": "case",
        "brand": "Example",
        "model": "Test Case",
        "spec_source_url": "https://example.com/case",
        "manual_url": "https://example.com/case.pdf",
        "spec_status": "unverified",
        "specs": {
            "supported_form_factors": ["atx"],
            "max_gpu_length_mm": 360,
            "max_cooler_height_mm": 165,
            "max_psu_length_mm": 180,
            "supported_psu_form_factors": ["atx"],
            "front_radiator_sizes_mm": [360],
            "top_radiator_sizes_mm": [],
        },
    }
    write_part(tmp_path, case)

    [part] = load_catalog(tmp_path)

    assert isinstance(part.specs, CaseSpecs)
    assert part.specs.max_gpu_length_with_front_rad_mm is None  # unknown, not zero


def test_verified_part_needs_a_date(tmp_path):
    write_part(tmp_path, example_gpu(spec_status="verified"))

    assert "verified parts need verified_at" in problems_for(tmp_path)


def test_file_name_must_match_slug(tmp_path):
    write_part(tmp_path, example_gpu(), filename="something-else")

    assert "file name must match slug 'example-gpu'" in problems_for(tmp_path)


def test_real_catalog_is_valid():
    load_catalog()


def test_empty_directory_returns_empty_list(tmp_path):
    assert load_catalog(tmp_path) == []


def test_empty_yaml_file_is_rejected(tmp_path):
    folder = tmp_path / "gpu"
    folder.mkdir()
    (folder / "empty.yaml").write_text("", encoding="utf-8")

    assert "file: Input should be a valid dictionary" in problems_for(tmp_path)


def test_invalid_yaml_syntax_is_rejected(tmp_path):
    folder = tmp_path / "gpu"
    folder.mkdir()
    (folder / "broken.yaml").write_text("slug: [unclosed", encoding="utf-8")

    assert "not valid YAML" in problems_for(tmp_path)


def test_non_utf8_yaml_file_is_rejected(tmp_path):
    folder = tmp_path / "gpu"
    folder.mkdir()
    (folder / "bad-bytes.yaml").write_bytes(b"slug: \xff\xfe")

    assert "not valid UTF-8" in problems_for(tmp_path)


def test_folder_must_match_category(tmp_path):
    folder = tmp_path / "case"
    folder.mkdir()
    (folder / "example-gpu.yaml").write_text(yaml.safe_dump(example_gpu()), encoding="utf-8")

    assert "folder must match category 'gpu'" in problems_for(tmp_path)


def test_duplicate_slug_is_rejected(tmp_path):
    write_part(tmp_path, example_gpu())
    case_folder = tmp_path / "case"
    case_folder.mkdir()
    (case_folder / "example-gpu.yaml").write_text(yaml.safe_dump(example_gpu()), encoding="utf-8")

    assert "already used by" in problems_for(tmp_path)


def test_multiple_broken_files_are_reported_together(tmp_path):
    write_part(tmp_path, example_gpu(slug="Bad_Slug"), filename="bad-one")
    write_part(tmp_path, example_gpu(spec_source_url="not-a-url"), filename="bad-two")

    problems = problems_for(tmp_path)

    assert "bad-one.yaml" in problems
    assert "bad-two.yaml" in problems


@pytest.mark.parametrize(
    ("part", "expected"),
    [
        (example_gpu(slug="Bad_Slug"), "slug"),
        (example_gpu(category="monitor"), "category"),
        (example_gpu(spec_source_url="not-a-url"), "spec_source_url"),
        (
            example_gpu(
                specs=example_gpu()["specs"] | {"performance_tier": 6},
            ),
            "performance_tier",
        ),
        (
            example_gpu(
                specs=example_gpu()["specs"] | {"length_mm": -1},
            ),
            "length_mm",
        ),
        (
            {
                "slug": "example-board",
                "category": "motherboard",
                "brand": "Example",
                "model": "Board",
                "spec_source_url": "https://example.com/board",
                "spec_status": "unverified",
                "specs": {
                    "socket": "AM5",
                    "chipset": "B650",
                    "form_factor": "atx",
                    "memory_type": "ddr5",
                    "ram_slots": 4,
                    "m2_slots": 2,
                },
            },
            "motherboard parts need manual_url",
        ),
        (
            {
                "slug": "example-aio",
                "category": "cooler",
                "brand": "Example",
                "model": "AIO",
                "spec_source_url": "https://example.com/aio",
                "manual_url": "https://example.com/aio.pdf",
                "spec_status": "unverified",
                "specs": {"cooler_type": "aio", "supported_sockets": ["AM5"]},
            },
            "AIO coolers need radiator size",
        ),
        (
            {
                "slug": "example-case",
                "category": "case",
                "brand": "Example",
                "model": "Case",
                "spec_source_url": "https://example.com/case",
                "manual_url": "https://example.com/case.pdf",
                "spec_status": "unverified",
                "specs": {
                    "supported_form_factors": ["atx"],
                    "max_gpu_length_mm": 360,
                    "max_cooler_height_mm": 165,
                    "max_psu_length_mm": 180,
                    "supported_psu_form_factors": ["atx"],
                    "front_radiator_sizes_mm": [300],
                    "top_radiator_sizes_mm": [],
                },
            },
            "front_radiator_sizes_mm",
        ),
    ],
)
def test_invalid_records_are_rejected(tmp_path, part, expected):
    write_part(tmp_path, part)

    assert expected in problems_for(tmp_path)


def test_verified_part_with_date_loads(tmp_path):
    write_part(tmp_path, example_gpu(spec_status="verified", verified_at="2026-12-19"))

    [part] = load_catalog(tmp_path)

    assert part.spec_status == "verified"
    assert str(part.verified_at) == "2026-12-19"


@pytest.mark.parametrize(
    ("box", "problem"),
    [
        ({"included_cooler": "AMD Wraith Stealth"}, "need cooler_included: true"),
        ({"cooler_included": False, "included_cooler_height_mm": 47}, "need cooler_included"),
        ({"cooler_included": True}, "needs the cooler's name"),
    ],
)
def test_boxed_cooler_details_must_agree(box, problem):
    from app.schemas.parts import CpuSpecs

    specs = {"socket": "AM5", "tdp_w": 65, "memory_types_supported": ["ddr5"]}
    with pytest.raises(ValueError, match=problem):
        CpuSpecs.model_validate(specs | {"performance_tier": 2} | box)


def test_real_catalog_cpus_say_what_is_in_the_box_where_the_maker_does():
    cpus = {p.slug: p.specs for p in load_catalog() if p.category is Category.CPU}

    assert cpus["amd-ryzen-5-7600"].included_cooler == "AMD Wraith Stealth"
    assert cpus["amd-ryzen-5-7600"].included_cooler_height_mm is None  # AMD doesn't say
    assert cpus["intel-core-i5-14400f"].included_cooler_height_mm == 47
