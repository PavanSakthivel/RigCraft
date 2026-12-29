"""Airflow and radiator checklist, only from the case's published mounts and fans plus the
cooler type. Anything the catalog doesn't hold is listed as Unknown, never guessed."""

from app.advisor.sizing import one
from app.rules.engine import Build
from app.schemas.advisor import ChecklistItem
from app.schemas.analysis import RadiatorPosition, Verdict
from app.schemas.parts import Category, CoolerType


def airflow_checklist(build: Build) -> list[ChecklistItem]:
    case, cooler = one(build, Category.CASE), one(build, Category.COOLER)
    if case is None:
        return [
            ChecklistItem(
                topic="Case", verdict=Verdict.UNKNOWN, message="Choose a case for this checklist."
            )
        ]

    items = []
    if cooler is None:
        items.append(
            ChecklistItem(topic="Cooler", verdict=Verdict.UNKNOWN, message="Choose a CPU cooler.")
        )
    elif cooler.specs.cooler_type is CoolerType.AIR:
        items.append(air_cooler_clearance(case.specs, cooler.specs))
    else:
        items.extend(radiator_items(case.specs, cooler.specs, build.radiator_position))

    fans = case.specs.included_fans_summary
    items.append(
        ChecklistItem(
            topic="Included fans",
            verdict=Verdict.PASS if fans else Verdict.UNKNOWN,
            message=f"The case comes with {fans}." if fans else "Not published by the case maker.",
            fields_used=["case.included_fans_summary"] if fans else [],
            missing_fields=[] if fans else ["case.included_fans_summary"],
        )
    )
    manual = f" ({case.manual_url})" if case.manual_url else ""
    items.append(
        ChecklistItem(
            topic="Intake and exhaust balance",
            verdict=Verdict.UNKNOWN,
            message=(
                "RigCraft doesn't store the case's fan positions as numbers yet, so it can't "
                f"count intake against exhaust. Check the fan layout in the case manual{manual}."
            ),
        )
    )
    return items


def air_cooler_clearance(case, cooler) -> ChecklistItem:
    if cooler.height_mm is None:  # a stock cooler whose height the CPU maker doesn't publish
        return ChecklistItem(
            topic="Cooler height",
            verdict=Verdict.UNKNOWN,
            message="The cooler's height isn't published, so it can't be checked.",
            fields_used=["case.max_cooler_height_mm"],
            missing_fields=["cooler.height_mm"],
        )
    spare = case.max_cooler_height_mm - cooler.height_mm
    fields = ["cooler.height_mm", "case.max_cooler_height_mm"]
    if spare < 0:
        message = f"The cooler is {-spare:g} mm taller than the case allows."
        return ChecklistItem(
            topic="Cooler height", verdict=Verdict.ERROR, message=message, fields_used=fields
        )
    message = (
        f"{spare:g} mm to spare "
        f"({cooler.height_mm:g} mm cooler, {case.max_cooler_height_mm:g} mm limit)."
    )
    return ChecklistItem(
        topic="Cooler height", verdict=Verdict.PASS, message=message, fields_used=fields
    )


def radiator_items(case, cooler, position: RadiatorPosition | None) -> list[ChecklistItem]:
    size = cooler.radiator_size_mm
    mounts = {
        RadiatorPosition.FRONT: case.front_radiator_sizes_mm,
        RadiatorPosition.TOP: case.top_radiator_sizes_mm,
    }
    fits = [p for p, sizes in mounts.items() if size in sizes]
    fields = [
        "cooler.radiator_size_mm",
        "case.front_radiator_sizes_mm",
        "case.top_radiator_sizes_mm",
    ]

    if not fits:
        mount = ChecklistItem(
            topic="Radiator mount",
            verdict=Verdict.ERROR,
            message=f"No front or top mount in this case takes a {size} mm radiator.",
            fields_used=fields,
        )
    elif position is None:
        where = " or ".join(str(p) for p in fits)
        mount = ChecklistItem(
            topic="Radiator mount",
            verdict=Verdict.UNKNOWN,
            message=f"A {size} mm radiator fits at the {where}. Choose where you'll mount it.",
            fields_used=fields,
        )
    elif position in fits:
        mount = ChecklistItem(
            topic="Radiator mount",
            verdict=Verdict.PASS,
            message=f"The {size} mm radiator fits at the {position}.",
            fields_used=fields,
        )
    else:
        mount = ChecklistItem(
            topic="Radiator mount",
            verdict=Verdict.ERROR,
            message=f"The {size} mm radiator doesn't fit at the {position}; "
            f"it fits at the {' or '.join(str(p) for p in fits)}.",
            fields_used=fields,
        )

    if position is None or position not in fits:
        return [mount]
    return [mount, radiator_thickness(case, cooler, position)]


def radiator_thickness(case, cooler, position: RadiatorPosition) -> ChecklistItem:
    limit_field = f"case.{position}_rad_max_thickness_mm"
    values = {
        limit_field: getattr(case, f"{position}_rad_max_thickness_mm"),
        "cooler.radiator_thickness_mm": cooler.radiator_thickness_mm,
        "cooler.fan_thickness_mm": cooler.fan_thickness_mm,
    }
    missing = [name for name, value in values.items() if value is None]
    if missing:
        return ChecklistItem(
            topic="Radiator thickness",
            verdict=Verdict.UNKNOWN,
            message="Can't compare radiator and fan thickness; not published: "
            f"{', '.join(missing)}.",
            fields_used=[n for n in values if n not in missing],
            missing_fields=missing,
        )
    stack = cooler.radiator_thickness_mm + cooler.fan_thickness_mm
    limit = values[limit_field]
    ok = stack <= limit
    return ChecklistItem(
        topic="Radiator thickness",
        verdict=Verdict.PASS if ok else Verdict.ERROR,
        message=(
            f"{cooler.radiator_thickness_mm:g} mm radiator + {cooler.fan_thickness_mm:g} mm fans "
            f"= {stack:g} mm, {'within' if ok else 'over'} the {limit:g} mm {position} limit."
        ),
        fields_used=list(values),
    )
