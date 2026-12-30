"""Étape 7 : Livraison (BL), passeport digital et notation atelier (boucle fermée)."""
import math
import random

from simulator.clock import add_working_hours, working_hours_between
from simulator.config import WIP_STAGES
from simulator.events import make_event


def run(
    lot: dict,
    state: dict[str, dict],
    pending_ratings: list[dict],
    rng: random.Random,
) -> tuple[list[dict], dict]:
    """Clôture le lot, programme le retour de note atelier et génère le résumé JSONL."""
    events: list[dict] = []
    end_ts = add_working_hours(lot["t"], rng.uniform(0.75, 2.0))
    good_qty = lot["good_qty"]
    final_cartons = max(1, math.ceil(good_qty / 40)) if good_qty > 0 else 0

    events.append(
        make_event(
            rng,
            end_ts,
            "DELIVERY_CONFIRMED",
            lot,
            stage="REMISE",
            bl_id=lot["bl_id"],
            qty_delivered=good_qty,
            cartons=final_cartons,
            scan_type="QR",
            digital_passport_active=(good_qty > 0),
            status="REMISE_CONFIRMEE",
        )
    )

    start_ts = lot["start_ts"]
    deadline_ts = lot["deadline_ts"]
    workshop = state[lot["workshop_id"]]["workshop"]

    on_time = end_ts <= deadline_ts
    working_dur_h = working_hours_between(start_ts, end_ts)
    wall_dur_h = round((end_ts - start_ts).total_seconds() / 3600.0, 2)
    delay_working_h = 0.0 if on_time else working_hours_between(deadline_ts, end_ts)
    delay_wall_h = 0.0 if on_time else round((end_ts - deadline_ts).total_seconds() / 3600.0, 2)
    wip_dur_wh = working_hours_between(lot["wip_start_ts"], lot["wip_end_ts"])

    compliance_pct = round(
        ((len(WIP_STAGES) - lot["missing_scans"]) / len(WIP_STAGES)) * 100.0, 1
    )
    quality_eval = round(
        max(
            45.0,
            min(
                100.0,
                workshop["quality"]
                - lot["total_major_detected"] * 3
                - lot["total_major_escaped"] * 10
                - lot["scrapped_total"] * 5
                - min(12.0, lot["total_minor"] * 0.5),
            ),
        ),
        1,
    )
    delay_eval = 100.0 if on_time else max(15.0, 100.0 - delay_working_h * 5.0)
    sav_eval = max(40.0, 100.0 - lot["total_major_escaped"] * 15.0 - (0.0 if on_time else 5.0))
    final_score = round(
        0.40 * quality_eval
        + 0.30 * delay_eval
        + 0.20 * compliance_pct
        + 0.10 * sav_eval,
        2,
    )

    events.append(
        make_event(
            rng,
            end_ts,
            "WORKSHOP_RATED",
            lot,
            stage="NOTATION",
            final_score=final_score,
            quality_eval=quality_eval,
            delay_eval=round(delay_eval, 1),
            compliance_pct=compliance_pct,
            sav_eval=sav_eval,
            on_time=on_time,
        )
    )

    # Injecte la note en différé (uniquement visible pour les commandes arrivant >= end_ts)
    pending_ratings.append(
        {
            "end_ts": end_ts,
            "workshop_id": lot["workshop_id"],
            "quality_eval": quality_eval,
            "compliance_pct": compliance_pct,
            "sav_eval": sav_eval,
            "expected_wip_wh": round(lot["expected_wip_min_total"] / 60.0, 2),
            "actual_wip_wh": round(lot["actual_wip_min_total"] / 60.0, 2),
        }
    )

    summary = {
        "request_id": lot["request_id"],
        "order_id": lot["order_id"],
        "lot_index": lot["lot_index"],
        "lots_total": lot["lots_total"],
        "model": lot["model"],
        "workshop_id": lot["workshop_id"],
        "fabric_ref": lot["fabric_ref"],
        "qty_initial": lot["qty_initial"],
        "qty_final_ok": good_qty,
        "qty_scrapped": lot["scrapped_total"],
        "scenario": lot["scenario"],
        "start_ts": start_ts.isoformat(),
        "prep_done_ts": lot["prep_done_ts"].isoformat(),
        "wip_start_ts": lot["wip_start_ts"].isoformat(),
        "wip_end_ts": lot["wip_end_ts"].isoformat(),
        "end_ts": end_ts.isoformat(),
        "deadline_ts": deadline_ts.isoformat(),
        "deadline_working_h": lot["deadline_working_h"],
        "queue_wait_wh": lot["queue_wait_wh"],
        "wip_duration_wh": wip_dur_wh,
        "working_duration_h": working_dur_h,
        "wall_duration_h": wall_dur_h,
        "on_time": on_time,
        "delay_working_h": delay_working_h,
        "delay_wall_h": delay_wall_h,
        "defects_minor": lot["total_minor"],
        "defects_major_detected": lot["total_major_detected"],
        "defects_major_escaped": lot["total_major_escaped"],
        "defect_types": sorted(set(lot["all_defect_types"])),
        "p0_rework": lot["p0_rework"],
        "p2_controls": lot["p2_controls"],
        "p3_rework": lot["p3_rework"],
        "compliance_pct": compliance_pct,
        "dispatch_score": lot["dispatch_score"],
        "dispatch_rank": lot["dispatch_rank"],
        "rejections_before_accept": lot["rejections_before_accept"],
        "final_score": final_score,
    }
    return events, summary
