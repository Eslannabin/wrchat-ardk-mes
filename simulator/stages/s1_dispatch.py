"""Étape 1 : Dispatch, scoring live et acceptation/refus mobile côté atelier."""
import random

from simulator.clock import add_working_minutes
from simulator.events import make_event
from simulator.state import live_score


def run(
    lot: dict,
    state: dict[str, dict],
    assigned_this_order: set[str],
    rng: random.Random,
) -> tuple[list[dict], dict]:
    """Propose le lot aux ateliers classés jusqu'à acceptation (QR d'ordre)."""
    events: list[dict] = []
    lot_qty = lot["qty_initial"]
    deadline_wh = lot["deadline_working_h"]

    # Construire la liste ordonnée des candidats sans doublons
    candidates = list(lot["preferred_order"])
    for wid, st in state.items():
        if wid not in candidates and st["workshop"]["capacity"] >= lot_qty:
            candidates.append(wid)
    # Tri stable : favorise un atelier différent des autres lots de la même commande
    candidates.sort(key=lambda wid: wid in assigned_this_order)

    t = lot["t"]
    rejections = 0
    chosen_wid = candidates[-1]
    chosen_score = 0.0
    chosen_rank = len(candidates)

    for rank, wid in enumerate(candidates, start=1):
        st = state[wid]
        score, est_wait = live_score(st, lot_qty, t, deadline_wh)
        lot["workshop_id"] = wid

        events.append(
            make_event(
                rng,
                t,
                "DISPATCH_CREATED",
                lot,
                stage="DISPATCH",
                status="DISPATCHED",
                dispatch_score=score,
                est_queue_wait_wh=est_wait,
                dispatch_rank=rank,
            )
        )
        t = add_working_minutes(t, rng.randint(10, 35))

        is_last = rank == len(candidates)
        refuse_prob = 0.22 if est_wait > 10.0 else 0.05
        if not is_last and rng.random() < refuse_prob:
            rejections += 1
            events.append(
                make_event(
                    rng,
                    t,
                    "ORDER_REJECTED",
                    lot,
                    stage="RECEPTION",
                    scan_type="QR",
                    status="REFUSED",
                    reason="capacity_or_delay",
                )
            )
            t = add_working_minutes(t, rng.randint(10, 20))
            continue

        chosen_wid = wid
        chosen_score = score
        chosen_rank = rank
        events.append(
            make_event(
                rng,
                t,
                "ORDER_ACCEPTED",
                lot,
                stage="RECEPTION",
                scan_type="QR",
                status="ACCEPTED",
            )
        )
        break

    assigned_this_order.add(chosen_wid)
    lot["workshop_id"] = chosen_wid
    lot["dispatch_score"] = chosen_score
    lot["dispatch_rank"] = chosen_rank
    lot["rejections_before_accept"] = rejections
    lot["t"] = t
    return events, lot
