"""Étape 3 : Prototype obligatoire P0 (photos Face/Dos/Détail + validation)."""
import random

from simulator.clock import add_working_hours
from simulator.events import make_event


def run(lot: dict, rng: random.Random) -> tuple[list[dict], dict]:
    """Simule l'envoi P0 et une éventuelle boucle REWORK avant la série."""
    events: list[dict] = []
    t = add_working_hours(lot["t"], rng.uniform(2.5, 5.5))

    p0_rework = lot["scenario"] == "quality_spike" and rng.random() < 0.65
    events.append(
        make_event(
            rng,
            t,
            "PROTOTYPE_P0",
            lot,
            stage="P0",
            photos=["face", "dos", "detail_couture"],
            status="REWORK" if p0_rework else "VALIDATED",
            attempt=1,
        )
    )

    if p0_rework:
        t = add_working_hours(t, rng.uniform(3.0, 6.0))
        events.append(
            make_event(
                rng,
                t,
                "PROTOTYPE_P0",
                lot,
                stage="P0",
                photos=["face", "dos", "detail_couture"],
                status="VALIDATED",
                attempt=2,
            )
        )

    lot["p0_rework"] = p0_rework
    lot["t"] = t
    return events, lot
