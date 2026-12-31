"""Some boards switch off SATA ports when an M.2 slot is in use, or the other way round.

The maker's note is free text, so this check can't tell which slot a drive goes in: it
warns and quotes the note whenever the build has both kinds of drive.
"""

from app.rules.engine import Outcome, check
from app.rules.m2_slots import m2_drives
from app.schemas.analysis import Verdict
from app.schemas.parts import StorageFormFactor


@check(
    id="m2-sata-sharing",
    title="M.2 and SATA sharing",
    needs=["storage.form_factor"],
    optional=["motherboard.m2_shares_sata", "motherboard.m2_sata_sharing_notes"],
)
def m2_sata_sharing(specs):
    form_factors = specs["storage.form_factor"]
    m2 = m2_drives(form_factors)
    sata = sum(f is StorageFormFactor.SATA_2_5 for f in form_factors)
    if not (m2 and sata):
        return Outcome(
            Verdict.PASS, "The build doesn't use both M.2 and SATA drives, so none can share lanes."
        )
    shares, note = specs["motherboard.m2_shares_sata"], specs["motherboard.m2_sata_sharing_notes"]
    if shares is False:
        return Outcome(Verdict.PASS, "The board's maker lists no M.2 slot that shares SATA lanes.")
    if shares is None:
        return Outcome(
            Verdict.UNKNOWN,
            "The catalog doesn't say which of this board's M.2 slots share lanes with SATA "
            "ports. Check the board's manual before you choose a slot.",
        )
    said = f'The board\'s maker says: "{note}"' if note else "Some M.2 slots share SATA lanes."
    return Outcome(
        Verdict.WARNING,
        f"{said} Choose the M.2 slot and SATA ports so that every drive stays enabled.",
    )
