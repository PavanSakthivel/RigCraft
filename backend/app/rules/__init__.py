"""Compatibility checks, one module each. A check only runs if it is listed in CHECKS."""

from app.rules.board_form_factor import board_form_factor
from app.rules.cooler_height import cooler_height
from app.rules.cooler_socket import cooler_socket
from app.rules.cpu_socket import cpu_socket
from app.rules.gpu_length import gpu_length
from app.rules.gpu_length_front_radiator import gpu_length_front_radiator
from app.rules.gpu_power import gpu_power
from app.rules.m2_sata_sharing import m2_sata_sharing
from app.rules.m2_slots import m2_slots
from app.rules.memory_type import memory_type
from app.rules.psu_form_factor import psu_form_factor
from app.rules.psu_length import psu_length
from app.rules.psu_wattage import psu_wattage
from app.rules.radiator_size import radiator_size
from app.rules.radiator_thickness import radiator_thickness
from app.rules.ram_height import ram_height
from app.rules.ram_slots import ram_slots

CHECKS = (
    cpu_socket,
    memory_type,
    ram_slots,
    m2_slots,
    m2_sata_sharing,
    board_form_factor,
    gpu_length,
    gpu_length_front_radiator,
    cooler_socket,
    cooler_height,
    ram_height,
    radiator_size,
    radiator_thickness,
    psu_form_factor,
    psu_length,
    psu_wattage,
    gpu_power,
)
