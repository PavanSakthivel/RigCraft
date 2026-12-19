from app.rules.engine import Outcome, check
from app.schemas.analysis import Verdict


def normalise(socket: str) -> str:
    """Treat "LGA 1700", "lga1700" and Intel's "FCLGA1700" as the same socket."""
    return "".join(c for c in socket.lower() if c.isalnum()).removeprefix("fc")


@check(id="cpu-socket", title="CPU socket", needs=["cpu.socket", "motherboard.socket"])
def cpu_socket(specs):
    cpu, board = specs["cpu.socket"], specs["motherboard.socket"]
    if normalise(cpu) != normalise(board):
        return Outcome(Verdict.ERROR, f"The CPU needs socket {cpu}, but the board has {board}.")
    return Outcome(Verdict.PASS, f"The CPU and the board both use socket {board}.")
