from app.rules.engine import Outcome, check
from app.schemas.analysis import Verdict


@check(id="memory-type", title="Memory type", needs=["ram.memory_type", "motherboard.memory_type"])
def memory_type(specs):
    ram = specs["ram.memory_type"].upper()
    board = specs["motherboard.memory_type"].upper()
    if ram != board:
        return Outcome(Verdict.ERROR, f"The RAM is {ram}, but the board only takes {board}.")
    return Outcome(Verdict.PASS, f"The RAM and the board are both {board}.")
