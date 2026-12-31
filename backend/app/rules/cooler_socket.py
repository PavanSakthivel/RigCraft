from app.rules.cpu_socket import normalise
from app.rules.engine import Outcome, check
from app.schemas.analysis import Verdict


@check(
    id="cooler-socket",
    title="CPU cooler socket",
    needs=["cpu.socket", "cooler.supported_sockets"],
)
def cooler_socket(specs):
    socket, supported = specs["cpu.socket"], specs["cooler.supported_sockets"]
    if normalise(socket) in {normalise(s) for s in supported}:
        return Outcome(Verdict.PASS, f"The cooler's maker lists socket {socket}.")
    return Outcome(
        Verdict.ERROR,
        f"The CPU uses socket {socket}, but the cooler only mounts on {', '.join(supported)}.",
    )
