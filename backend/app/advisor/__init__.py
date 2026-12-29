"""Setup advisor: PSU and UPS sizing, airflow checklist, workload guide and presets."""

from app.advisor.airflow import airflow_checklist
from app.advisor.sizing import size_psu, size_ups
from app.advisor.workload import workload_guide
from app.rules.engine import Build
from app.schemas.advisor import SetupAdvice
from app.schemas.analysis import RadiatorPosition
from app.schemas.builds import Workload


def advise(
    build: Build,
    workload: Workload | None,
    monitor_w: int | None,
    ups_power_factor: float,
    ups_runtime_margin: float,
) -> SetupAdvice:
    power = size_psu(build)
    position: RadiatorPosition | None = build.radiator_position
    return SetupAdvice(
        power=power,
        ups=size_ups(power, monitor_w, ups_power_factor, ups_runtime_margin),
        airflow=airflow_checklist(build, position),
        workload=workload_guide(build, workload),
    )
