from app.rules.engine import Outcome, check
from app.schemas.analysis import Verdict
from app.schemas.parts import GpuPowerConnector


@check(
    id="gpu-power",
    title="Graphics card power connector",
    needs=["gpu.power_connector_type", "psu.has_native_12v2x6"],
)
def gpu_power(specs):
    connector, native = specs["gpu.power_connector_type"], specs["psu.has_native_12v2x6"]
    if connector is GpuPowerConnector.NONE:
        return Outcome(Verdict.PASS, "The card draws all its power from the PCIe slot.")
    if connector is GpuPowerConnector.EIGHT_PIN:
        return Outcome(Verdict.PASS, "The card uses 8-pin PCIe power cables.")
    if native:
        return Outcome(Verdict.PASS, "The power supply has a native 12V-2x6 cable for the card.")
    return Outcome(
        Verdict.WARNING,
        "The card needs a 12V-2x6 (16-pin) cable, which this power supply doesn't have. Use the "
        "adapter that comes with the card, plug every 8-pin end into a separate PSU cable, and "
        "push the 16-pin plug all the way in.",
    )
