"""Étape 4 : Pose de la puce NFC et association UID <-> QR final."""
import random

from simulator.clock import add_working_minutes
from simulator.config import NFC_LOCATIONS
from simulator.events import make_event


def run(lot: dict, rng: random.Random) -> tuple[list[dict], dict]:
    """Lie un identifiant NFC unique (UID) à un QR final de la plage du lot."""
    t = add_working_minutes(lot["t"], rng.randint(20, 50))
    sample_num = rng.randint(lot["serial_start"], lot["serial_end"])
    sample_uid = f"NFC-{lot['model_code']}-{rng.getrandbits(24):06X}"
    sample_qr = f"ARDK-{lot['ym_tag']}-{lot['model_code']}-{sample_num:04d}"

    ev = make_event(
        rng,
        t,
        "TAG_LINKED",
        lot,
        stage="TAGGING",
        nfc_uid=sample_uid,
        qr_final=sample_qr,
        nfc_location=rng.choice(NFC_LOCATIONS),
        status="LIES",
    )

    lot["prep_done_ts"] = t
    lot["t"] = t
    return [ev], lot
