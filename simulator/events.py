"""Fabrique d'événements JSON standardisée (prête pour Redis Streams)."""
import random
from datetime import datetime


def make_event(
    rng: random.Random,
    ts: datetime,
    event_type: str,
    lot: dict,
    workshop_id: str | None = None,
    **kwargs,
) -> dict:
    """Construit un événement WRCHAT-ARDK conforme au contrat JSON."""
    return {
        "event_id": f"evt-{rng.getrandbits(48):012x}",
        "timestamp": ts.isoformat(),
        "event_type": event_type,
        "request_id": lot["request_id"],
        "order_id": lot["order_id"],
        "lot_index": lot["lot_index"],
        "lots_total": lot["lots_total"],
        "model": lot["model"],
        "fabric_ref": lot["fabric_ref"],
        "workshop_id": workshop_id or lot["workshop_id"],
        "qty_total": lot["qty_initial"],
        "scenario_tag": lot["scenario"],
        **kwargs,
    }
