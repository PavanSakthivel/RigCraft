"""Compatibility checks, one module each. A check only runs if it is listed in CHECKS."""

from app.rules.board_form_factor import board_form_factor
from app.rules.cooler_height import cooler_height
from app.rules.cpu_socket import cpu_socket
from app.rules.gpu_length import gpu_length
from app.rules.gpu_length_front_radiator import gpu_length_front_radiator
from app.rules.memory_type import memory_type
from app.rules.psu_form_factor import psu_form_factor
from app.rules.psu_length import psu_length
from app.rules.psu_wattage import psu_wattage
from app.rules.radiator_size import radiator_size

CHECKS = (
    cpu_socket,
    memory_type,
    board_form_factor,
    gpu_length,
    gpu_length_front_radiator,
    cooler_height,
    radiator_size,
    psu_form_factor,
    psu_length,
    psu_wattage,
)
