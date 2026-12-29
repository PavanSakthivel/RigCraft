"""Starter presets: built only from catalog parts, shown only when every part is verified."""

from pathlib import Path

import yaml

from app.config import BACKEND_DIR
from app.schemas.advisor import HiddenPreset, Preset, PresetList
from app.schemas.parts import SpecStatus

PRESETS_FILE = BACKEND_DIR / "data" / "presets.yaml"


def load_presets(path: Path = PRESETS_FILE) -> list[Preset]:
    raw = yaml.safe_load(path.read_text(encoding="utf-8")) or []
    return [Preset.model_validate(item) for item in raw]


def available_presets(presets: list[Preset], statuses: dict[str, str]) -> PresetList:
    """`statuses` maps each catalog slug to its spec_status (the enum or the database's
    string). A slug missing from the catalog counts as unverified."""
    shown, hidden = [], []
    for preset in presets:
        unverified = list(
            dict.fromkeys(s for s in preset.part_slugs if statuses.get(s) != SpecStatus.VERIFIED)
        )
        if unverified:
            hidden.append(
                HiddenPreset(slug=preset.slug, name=preset.name, unverified_parts=unverified)
            )
        else:
            shown.append(preset)
    return PresetList(presets=shown, hidden=hidden)
