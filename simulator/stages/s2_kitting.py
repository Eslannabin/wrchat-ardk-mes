"""Étape 2 : Préparation/expédition du kit matières et réception QR à l'atelier."""
import math
import random

from simulator.clock import add_working_hours
from simulator.events import make_event


def run(lot: dict, rng: random.Random) -> tuple[list[dict], dict]:
    """Simule KIT_SHIPPED (Hub ARDK) puis KIT_RECEIVED (scan QR mobile)."""
    events: list[dict] = []
    t = lot["t"]
    lot_qty = lot["qty_initial"]
    kit_id = lot["kit_id"]

    t = add_working_hours(t, rng.uniform(1.0, 2.5))
    init_cartons = max(1, math.ceil(lot_qty / 40))
    events.append(
        make_event(
            rng,
            t,
            "KIT_SHIPPED",
            lot,
            stage="KITTING",
            kit_id=kit_id,
            cartons=init_cartons,
            weight_kg=round(lot_qty * 0.318, 1),
            status="IN_TRANSIT",
        )
    )

    t = add_working_hours(t, rng.uniform(1.0, 2.5))
    events.append(
        make_event(
            rng,
            t,
            "KIT_RECEIVED",
            lot,
            stage="RECEPTION_KIT",
            kit_id=kit_id,
            scan_type="QR",
            status="OK",
        )
    )

    lot["t"] = t
    return events, lot
