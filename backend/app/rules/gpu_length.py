from app.rules.engine import check
from app.rules.limits import within_limit


@check(id="gpu-length", title="GPU length", needs=["gpu.length_mm", "case.max_gpu_length_mm"])
def gpu_length(specs):
    return within_limit("graphics card", specs["gpu.length_mm"], specs["case.max_gpu_length_mm"])
