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
