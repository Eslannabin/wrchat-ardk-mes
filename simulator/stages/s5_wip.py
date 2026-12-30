"""Étape 5 : Mise en file réelle, jalons WIP (QR/NFC) et contrôles P2."""
import random

from simulator.clock import (
    add_working_hours,
    add_working_minutes,
    snap_to_work_time,
    working_hours_between,
)
from simulator.config import DEFECT_TYPES_BY_STAGE, OPERATORS, WIP_STAGES
from simulator.events import make_event


def run(
    lot: dict,
    state: dict[str, dict],
    rng: random.Random,
) -> tuple[list[dict], dict]:
    """Simule l'attente sur ligne, les 6 jalons de confection, les défauts et P2."""
    events: list[dict] = []
    wid = lot["workshop_id"]
    st = state[wid]
    workshop = st["workshop"]
    affinity = workshop["affinities"][lot["fabric_ref"]]
    scenario = lot["scenario"]
    prep_done_ts = lot["prep_done_ts"]

    # File d'attente réelle sur la ligne libre au plus tôt
    line_idx = min(range(len(st["slots"])), key=lambda i: st["slots"][i])
    slot_ready_ts = snap_to_work_time(st["slots"][line_idx])
    wip_start_ts = max(prep_done_ts, slot_ready_ts)
    queue_wait_wh = working_hours_between(prep_done_ts, wip_start_ts)
    line_id = f"{wid}-L{line_idx + 1}"

    if queue_wait_wh > 0.25:
        events.append(
            make_event(
                rng,
                prep_done_ts,
                "QUEUE_WAIT",
                lot,
                stage="QUEUE",
                line_id=line_id,
                queue_wait_wh=queue_wait_wh,
                resume_at=wip_start_ts.isoformat(),
                status="WAITING_LINE",
            )
        )

    t = wip_start_ts
    good_qty = lot["qty_initial"]
    scrapped_total = 0
    total_minor = 0
    total_major_detected = 0
    total_major_escaped = 0
    p2_controls = 0
    missing_scans = 0
    all_defect_types: list[str] = []
    expected_wip_min_total = 0.0
    actual_wip_min_total = 0.0
    shock_mult = rng.uniform(1.8, 2.8) if scenario == "capacity_shock" else 1.0

    scen_def_mult = {
        "nominal": 0.45,
        "bottleneck_wip": 1.15,
        "quality_spike": 3.20,
        "scan_gap": 1.25,
        "capacity_shock": 1.40,
    }[scenario]

    for stage, scan_type, base_min, stage_def_rate in WIP_STAGES:
        operator = rng.choice(OPERATORS)
        factor = (1.0 / (affinity * workshop["speed_mult"])) * shock_mult
        if scenario == "bottleneck_wip" and stage in {"SURJET", "ASSEMBLAGE"}:
            factor *= rng.uniform(2.0, 3.2)

        expected_dur = base_min * (good_qty / 60.0)
        actual_dur = expected_dur * factor * rng.uniform(0.85, 1.25)
        expected_wip_min_total += expected_dur
        actual_wip_min_total += actual_dur
        t = add_working_minutes(t, actual_dur)

        recorded_scan = scan_type
        if scenario == "scan_gap" and rng.random() < 0.45:
            recorded_scan = "MISSING"
            missing_scans += 1

        eff_rate = min(0.18, (stage_def_rate * scen_def_mult) / affinity)
        stage_major = sum(1 for _ in range(good_qty) if rng.random() < eff_rate * 0.28)
        stage_minor = sum(
            1 for _ in range(max(0, good_qty - stage_major)) if rng.random() < eff_rate
        )
        stage_major = min(stage_major, max(0, good_qty // 10))
        stage_minor = min(stage_minor, max(0, good_qty - stage_major))

        stage_defect_types: list[str] = []
        if stage_major > 0 or stage_minor > 0:
            pool = DEFECT_TYPES_BY_STAGE[stage]
            n_types = min(len(pool), max(1, (stage_major + stage_minor) // 2))
            stage_defect_types = rng.sample(pool, k=n_types)
            all_defect_types.extend(stage_defect_types)

        detect_prob = 0.25 if recorded_scan == "MISSING" else 0.78
        caught_major = sum(1 for _ in range(stage_major) if rng.random() < detect_prob)
        escaped_major = stage_major - caught_major

        total_minor += stage_minor
        total_major_detected += caught_major
        total_major_escaped += escaped_major

        valid_at_stage = good_qty - caught_major
        photo_attached = (recorded_scan != "MISSING") and (rng.random() < 0.75)
        checklist_ok = None if recorded_scan == "MISSING" else (caught_major == 0)
        status = (
            "SCAN_MISSING"
            if recorded_scan == "MISSING"
            else ("ALERT_P2" if caught_major > 0 else "DONE")
        )

        events.append(
            make_event(
                rng,
                t,
                "WIP_SCAN",
                lot,
                stage=stage,
                line_id=line_id,
                scan_type=recorded_scan,
                operator=operator,
                qty_input=good_qty,
                qty_validated=valid_at_stage,
                defects_minor=stage_minor,
                defects_major=caught_major,
                defect_types=stage_defect_types,
                duration_min=round(actual_dur, 1),
                expected_duration_min=round(expected_dur, 1),
                checklist_ok=checklist_ok,
                photo_attached=photo_attached,
                shock_active=(scenario == "capacity_shock"),
                sync_delay_min=(rng.randint(35, 180) if recorded_scan == "MISSING" else 0),
                status=status,
            )
        )

        if caught_major > 0:
            p2_controls += 1
            t = add_working_hours(t, rng.uniform(1.0, 2.5))
            reworked_ok = sum(1 for _ in range(caught_major) if rng.random() < 0.72)
            scrapped = caught_major - reworked_ok
            good_qty -= scrapped
            scrapped_total += scrapped
            events.append(
                make_event(
                    rng,
                    t,
                    "CONTROL_P2",
                    lot,
                    stage=stage,
                    reworked_ok=reworked_ok,
                    scrapped=scrapped,
                    qty_remaining=good_qty,
                    status="PASS_AFTER_REWORK" if scrapped == 0 else "PASS_WITH_SCRAP",
                )
            )

    lot.update(
        {
            "line_idx": line_idx,
            "wip_start_ts": wip_start_ts,
            "queue_wait_wh": queue_wait_wh,
            "good_qty": good_qty,
            "scrapped_total": scrapped_total,
            "total_minor": total_minor,
            "total_major_detected": total_major_detected,
            "total_major_escaped": total_major_escaped,
            "p2_controls": p2_controls,
            "missing_scans": missing_scans,
            "all_defect_types": all_defect_types,
            "expected_wip_min_total": expected_wip_min_total,
            "actual_wip_min_total": actual_wip_min_total,
            "t": t,
        }
    )
    return events, lot
