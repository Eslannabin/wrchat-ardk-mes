"""Étape 6 : Contrôle qualité final P3 (AQL 2.5), sérialisation et libération ligne."""
import random

from simulator.clock import add_working_hours
from simulator.events import make_event


def aql_plan(lot_qty: int) -> tuple[int, int, int, int]:
    """Retourne (sample_size, ac_major, re_major, re_minor) — n=32 pour 91..280 pcs."""
    if lot_qty <= 50:
        return min(lot_qty, 8), 0, 1, 3
    if lot_qty <= 90:
        return 13, 1, 2, 4
    if lot_qty <= 280:
        return 32, 2, 3, 6
    return min(lot_qty, 50), 3, 4, 8


def run(
    lot: dict,
    state: dict[str, dict],
    rng: random.Random,
) -> tuple[list[dict], dict]:
    """Échantillonne le lot final, déclenche un REWORK si hors AQL et libère la ligne."""
    events: list[dict] = []
    t = add_working_hours(lot["t"], rng.uniform(0.75, 1.75))

    good_qty = lot["good_qty"]
    sample_size, ac_major, re_major, re_minor = aql_plan(max(1, good_qty))
    esc_maj = min(lot["total_major_escaped"], good_qty)
    esc_min = min(lot["total_minor"], max(0, good_qty - esc_maj))

    piece_pool = (
        ["MAJOR"] * esc_maj
        + ["MINOR"] * esc_min
        + ["OK"] * max(0, good_qty - esc_maj - esc_min)
    )

    p3_rework = False
    if piece_pool:
        sample = rng.sample(piece_pool, k=min(sample_size, len(piece_pool)))
        sample_major = sample.count("MAJOR")
        sample_minor = sample.count("MINOR")
        p3_status = (
            "REWORK" if (sample_major >= re_major or sample_minor >= re_minor) else "PASS"
        )
    else:
        sample = []
        sample_major, sample_minor, p3_status = 0, 0, "REWORK"

    serial_range = (
        f"ARDK-{lot['ym_tag']}-{lot['model_code']}-"
        f"{lot['serial_start']:04d}..{lot['serial_end']:04d}"
    )

    events.append(
        make_event(
            rng,
            t,
            "QC_P3_FINAL",
            lot,
            stage="QC_FINAL",
            method="AQL_2.5",
            sample_size=len(sample),
            ac_major=ac_major,
            re_major=re_major,
            sample_defects_major=sample_major,
            sample_defects_minor=sample_minor,
            qty_checked=good_qty,
            serial_range=serial_range,
            status=p3_status,
            attempt=1,
        )
    )

    if p3_status == "REWORK":
        p3_rework = True
        t = add_working_hours(t, rng.uniform(3.0, 6.5))
        lot["total_major_escaped"] = 0
        events.append(
            make_event(
                rng,
                t,
                "QC_P3_FINAL",
                lot,
                stage="QC_FINAL",
                method="AQL_2.5",
                sample_size=len(sample),
                ac_major=ac_major,
                re_major=re_major,
                sample_defects_major=0,
                sample_defects_minor=min(sample_minor, 2),
                qty_checked=good_qty,
                serial_range=serial_range,
                status="PASS",
                attempt=2,
            )
        )

    # Libère la ligne de confection dès la fin du QC final
    state[lot["workshop_id"]]["slots"][lot["line_idx"]] = t
    lot["p3_rework"] = p3_rework
    lot["wip_end_ts"] = t
    lot["t"] = t
    return events, lot
