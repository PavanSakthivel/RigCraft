from pathlib import Path

import yaml
from pydantic import ValidationError

from app.config import BACKEND_DIR
from app.schemas.parts import PartRecord

CATALOG_DIR = BACKEND_DIR / "data" / "parts"


class CatalogError(Exception):
    """Raised with every problem found, so one run shows them all."""

    def __init__(self, problems: list[str]):
        self.problems = problems
        super().__init__("Catalog has problems:\n" + "\n".join(f"- {p}" for p in problems))


def load_catalog(directory: Path = CATALOG_DIR) -> list[PartRecord]:
    parts: list[PartRecord] = []
    problems: list[str] = []
    seen: dict[str, str] = {}

    for path in sorted(directory.glob("*/*.yaml")):
        name = path.relative_to(directory).as_posix()
        try:
            raw = yaml.safe_load(path.read_text(encoding="utf-8"))
            part = PartRecord.model_validate(raw)
        except UnicodeDecodeError:
            problems.append(f"{name}: not valid UTF-8 text")
            continue
        except yaml.YAMLError as exc:
            problems.append(f"{name}: not valid YAML ({exc})")
            continue
        except ValidationError as exc:
            for error in exc.errors():
                where = ".".join(str(piece) for piece in error["loc"]) or "file"
                problems.append(f"{name}: {where}: {error['msg']}")
            continue

        if path.stem != part.slug:
            problems.append(f"{name}: file name must match slug '{part.slug}'")
        if path.parent.name != part.category:
            problems.append(f"{name}: folder must match category '{part.category}'")
        if part.slug in seen:
            problems.append(f"{name}: slug '{part.slug}' is already used by {seen[part.slug]}")
        seen[part.slug] = name
        parts.append(part)

    if problems:
        raise CatalogError(problems)
    return parts
