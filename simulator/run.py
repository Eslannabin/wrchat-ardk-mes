"""Chef d'orchestre du simulateur modulaire WRCHAT-ARDK (s1_dispatch -> s7_delivery)."""
import argparse
import json
import random
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

# Permet d'exécuter `python simulator/run.py` OU `python -m simulator.run`
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from simulator.clock import add_working_hours, snap_to_work_time
from simulator.config import (
    FABRICS,
    MODELS,
    QTY_CHOICES,
    QTY_WEIGHTS,
    SCENARIO_CHOICES,
    SCENARIO_WEIGHTS,
    TZ,
)
from simulator.stages import (
    s1_dispatch,
    s2_kitting,
    s3_prototype,
    s4_tagging,
    s5_wip,
    s6_qc_p3,
    s7_delivery,
)
from simulator.state import (
    compute_deadline_wh,
    flush_completed_ratings,
    init_workshop_state,
    plan_lots,
)


def simulate_order(
    idx: int,
    start_ts: datetime,
    state: dict[str, dict],
    pending_ratings: list[dict],
    rng: random.Random,
) -> tuple[list[dict], list[dict]]:
    """Fait traverser une commande (1 ou plusieurs lots) à travers les 7 étapes."""
    start_ts = snap_to_work_time(start_ts)
    scenario = rng.choices(SCENARIO_CHOICES, weights=SCENARIO_WEIGHTS)[0]
    qty_order = rng.choices(QTY_CHOICES, weights=QTY_WEIGHTS)[0]
    fabric = rng.choice(FABRICS)
    model_name, model_code = rng.choice(MODELS)
    deadline_wh = compute_deadline_wh(qty_order)
    deadline_ts = add_working_hours(start_ts, deadline_wh)

    order_num = 1000 + idx
    req_id = f"RD-2026-{order_num}"
    ym_tag = start_ts.strftime("%y-%m")

    lot_plans = plan_lots(qty_order, start_ts, deadline_wh, state, rng)
    lots_total = len(lot_plans)
    all_events: list[dict] = []
    summaries: list[dict] = []
    serial_cursor = 1
    assigned_this_order: set[str] = set()

    for lot_idx, plan in enumerate(lot_plans, start=1):
        lot_qty = plan["target_qty"]
        suffix = f"-{chr(64 + lot_idx)}" if lots_total > 1 else ""
        serial_start = serial_cursor
        serial_end = serial_cursor + lot_qty - 1
        serial_cursor = serial_end + 1

        # "Bâton de relais" transmis d'une étape à l'autre
        lot = {
            "request_id": req_id,
            "order_id": f"OP-2026-{order_num}{suffix}",
            "kit_id": f"KIT-2026-{idx:03d}{suffix}",
            "bl_id": f"BL-2026-{idx:03d}{suffix}",
            "lot_index": lot_idx,
            "lots_total": lots_total,
            "model": model_name,
            "model_code": model_code,
            "ym_tag": ym_tag,
            "serial_start": serial_start,
            "serial_end": serial_end,
            "fabric_ref": fabric,
            "qty_initial": lot_qty,
            "scenario": scenario,
            "start_ts": start_ts,
            "deadline_working_h": deadline_wh,
            "deadline_ts": deadline_ts,
            "preferred_order": plan["preferred_order"],
            "workshop_id": None,
            "t": start_ts,
        }

        ev, lot = s1_dispatch.run(lot, state, assigned_this_order, rng)
        all_events.extend(ev)

        ev, lot = s2_kitting.run(lot, rng)
        all_events.extend(ev)

        ev, lot = s3_prototype.run(lot, rng)
        all_events.extend(ev)

        ev, lot = s4_tagging.run(lot, rng)
        all_events.extend(ev)

        ev, lot = s5_wip.run(lot, state, rng)
        all_events.extend(ev)

        ev, lot = s6_qc_p3.run(lot, state, rng)
        all_events.extend(ev)

        ev, summary = s7_delivery.run(lot, state, pending_ratings, rng)
        all_events.extend(ev)
        summaries.append(summary)

    return all_events, summaries


def print_summary(summaries: list[dict], events: list[dict], state: dict[str, dict]) -> None:
    if not summaries:
        print("Aucun lot généré.")
        return
    n = len(summaries)
    ws_counts = Counter(s["workshop_id"] for s in summaries)
    sc_counts = Counter(s["scenario"] for s in summaries)
    late = [s for s in summaries if not s["on_time"]]
    split_lots = sum(1 for s in summaries if s["lots_total"] > 1)
    queued = [s["queue_wait_wh"] for s in summaries if s["queue_wait_wh"] > 0]
    p2_total = sum(s["p2_controls"] for s in summaries)
    p3_reworks = sum(1 for s in summaries if s["p3_rework"])
    scrapped = sum(s["qty_scrapped"] for s in summaries)
    rejections = sum(s["rejections_before_accept"] for s in summaries)

    print(f"\n=== Sanity Check ({n} lots, {len(events)} événements) ===")
    print("Répartition ateliers :", dict(sorted(ws_counts.items())))
    print("Répartition scénarios :", dict(sorted(sc_counts.items())))
    print(f"Commandes en retard   : {len(late)}/{n} ({len(late) / n * 100:.1f}%)")
    if late:
        avg_delay = sum(s["delay_working_h"] for s in late) / len(late)
        max_delay = max(s["delay_working_h"] for s in late)
        print(f"Retard ouvré (tardifs): moy={avg_delay:.1f} h, max={max_delay:.1f} h")
    if queued:
        print(f"Lots mis en file      : {len(queued)}/{n} (moy={sum(queued) / len(queued):.1f} h)")
    else:
        print("Lots mis en file      : 0")
    print(f"Lots fractionnés      : {split_lots} | Refus avant acceptation : {rejections}")
    print(f"Contrôles P2          : {p2_total} | Reworks P3 : {p3_reworks} | Pièces rebutées : {scrapped}")
    print("Scores finaux ateliers:")
    for wid, st in sorted(state.items()):
        print(
            f"  {wid} -> Q={st['rolling_quality']:.1f}, Proc={st['rolling_process']:.1f}, "
            f"SAV={st['rolling_sav']:.1f}, Speed={st['rolling_speed']:.2f}"
        )


def main(
    n_orders: int = 300,
    seed: int = 42,
    out_dir: str = "data/simulated",
    mean_interarrival_wh: float = 5.2,
) -> None:
    rng = random.Random(seed)
    out_path = Path(out_dir)
    out_path.mkdir(parents=True, exist_ok=True)

    base_ts = datetime(2026, 11, 1, 8, 0, tzinfo=TZ)  # Dimanche 1er nov 2026
    state = init_workshop_state(base_ts)
    pending_ratings: list[dict] = []

    all_events: list[dict] = []
    all_summaries: list[dict] = []

    arrival_ts = base_ts
    for i in range(1, n_orders + 1):
        if i > 1:
            arrival_ts = add_working_hours(arrival_ts, rng.expovariate(1.0 / mean_interarrival_wh))
        pending_ratings = flush_completed_ratings(arrival_ts, pending_ratings, state)
        evs, summs = simulate_order(i, arrival_ts, state, pending_ratings, rng)
        all_events.extend(evs)
        all_summaries.extend(summs)

    if all_summaries:
        final_ts = max(datetime.fromisoformat(s["end_ts"]) for s in all_summaries)
        flush_completed_ratings(final_ts, pending_ratings, state)

    all_events.sort(key=lambda e: (e["timestamp"], e["event_id"]))
    all_summaries.sort(key=lambda s: (s["start_ts"], s["order_id"]))

    events_text = "\n".join(json.dumps(e, ensure_ascii=False) for e in all_events) + "\n"
    summaries_text = "\n".join(json.dumps(s, ensure_ascii=False) for s in all_summaries) + "\n"

    (out_path / "events.jsonl").write_text(events_text, encoding="utf-8")
    (out_path / "orders_summary.jsonl").write_text(summaries_text, encoding="utf-8")

    print(
        f"Généré : {n_orders} commandes ({len(all_summaries)} lots), "
        f"{len(all_events)} événements dans {out_path}"
    )
    print_summary(all_summaries, all_events, state)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Simulateur modulaire QR/NFC WRCHAT-ARDK")
    parser.add_argument("--orders", type=int, default=300, help="Nombre de commandes à simuler")
    parser.add_argument("--seed", type=int, default=42, help="Graine aléatoire")
    parser.add_argument("--out", type=str, default="data/simulated", help="Dossier de sortie")
    parser.add_argument(
        "--interarrival",
        type=float,
        default=5.2,
        help="Intervalle moyen (en heures ouvrées) entre deux commandes",
    )
    args = parser.parse_args()
    main(
        n_orders=args.orders,
        seed=args.seed,
        out_dir=args.out,
        mean_interarrival_wh=args.interarrival,
    )
