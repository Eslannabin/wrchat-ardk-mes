"""État dynamique des ateliers, scoring temps réel et planification de lots."""
import math
import random
from datetime import datetime

from simulator.clock import add_working_hours, working_hours_between
from simulator.config import WIP_STAGES, WORKSHOPS


def init_workshop_state(base_ts: datetime) -> dict[str, dict]:
    """Initialise les lignes parallèles et les scores glissants des ateliers."""
    state: dict[str, dict] = {}
    for w in WORKSHOPS:
        state[w["id"]] = {
            "workshop": w,
            "slots": [base_ts for _ in range(w["parallel_lines"])],
            "rolling_quality": w["quality"],
            "rolling_process": 92.0,
            "rolling_sav": 95.0,
            "rolling_speed": w["speed_mult"],
        }
    return state


def flush_completed_ratings(
    current_ts: datetime,
    pending_ratings: list[dict],
    state: dict[str, dict],
    alpha: float = 0.25,
) -> list[dict]:
    """Intègre uniquement les notes des lots déjà livrés à current_ts (sans fuite du futur)."""
    ready = sorted(
        (r for r in pending_ratings if r["end_ts"] <= current_ts),
        key=lambda x: x["end_ts"],
    )
    still_pending = [r for r in pending_ratings if r["end_ts"] > current_ts]
    for r in ready:
        st = state[r["workshop_id"]]
        st["rolling_quality"] = (1 - alpha) * st["rolling_quality"] + alpha * r["quality_eval"]
        st["rolling_process"] = (1 - alpha) * st["rolling_process"] + alpha * r["compliance_pct"]
        st["rolling_sav"] = (1 - alpha) * st["rolling_sav"] + alpha * r["sav_eval"]
        obs_speed = max(0.55, min(1.30, r["expected_wip_wh"] / max(0.5, r["actual_wip_wh"])))
        st["rolling_speed"] = (1 - alpha * 0.5) * st["rolling_speed"] + (alpha * 0.5) * obs_speed
    return still_pending


def estimate_queue_wait_wh(st: dict, start_ts: datetime, prep_est_wh: float = 8.0) -> float:
    """Estime le temps d'attente en file (en heures ouvrées) sur la ligne libre au plus tôt."""
    earliest_slot = min(st["slots"])
    est_prep_done = add_working_hours(start_ts, prep_est_wh)
    return working_hours_between(est_prep_done, earliest_slot)


def compute_deadline_wh(qty: int) -> float:
    """Délai cible en heures ouvrées (120 pcs -> 28 h ouvrées ≈ 3.5 jours ouvrés)."""
    return float(max(24, round(16 + (qty / 60.0) * 6)))


def live_score(
    st: dict,
    lot_qty: int,
    start_ts: datetime,
    deadline_wh: float,
) -> tuple[float, float]:
    """Score MVP pondéré : Qualité 40%, Délais 30%, Process 20%, SAV 10% + attente file."""
    base_wip_wh = (sum(s[2] for s in WIP_STAGES) * (lot_qty / 60.0)) / 60.0
    prep_est_wh = 8.3
    queue_wh = estimate_queue_wait_wh(st, start_ts, prep_est_wh)
    est_total_wh = prep_est_wh + (base_wip_wh / st["rolling_speed"]) + 2.2 + queue_wh

    delay_score = max(
        0.0,
        min(
            100.0,
            (1.0 - max(0.0, est_total_wh - deadline_wh * 0.5) / (deadline_wh * 1.2)) * 100.0,
        ),
    )
    score = (
        0.40 * st["rolling_quality"]
        + 0.30 * delay_score
        + 0.20 * st["rolling_process"]
        + 0.10 * st["rolling_sav"]
    )
    return round(score, 2), round(queue_wh, 2)


def plan_lots(
    qty: int,
    start_ts: datetime,
    deadline_wh: float,
    state: dict[str, dict],
    rng: random.Random,
) -> list[dict]:
    """Affecte la commande à 1 atelier, ou fractionne automatiquement en lots si nécessaire."""
    ranked = sorted(
        state.values(),
        key=lambda st: live_score(st, min(qty, st["workshop"]["capacity"]), start_ts, deadline_wh)[0]
        + rng.uniform(-3.0, 3.0),
        reverse=True,
    )
    max_single_cap = max(st["workshop"]["capacity"] for st in ranked)
    top_wait_wh = estimate_queue_wait_wh(ranked[0], start_ts)

    need_split = (qty > max_single_cap) or (top_wait_wh > 14.0 and qty >= 120)
    if not need_split:
        eligible = [st for st in ranked if st["workshop"]["capacity"] >= qty]
        if eligible:
            return [{"target_qty": qty, "preferred_order": [st["workshop"]["id"] for st in eligible]}]

    chunks = []
    remaining = qty
    used_ids: set[str] = set()
    pool = ranked[:]
    while remaining > 0:
        candidates = [st for st in pool if st["workshop"]["id"] not in used_ids] or pool
        chosen = candidates[0]
        cap = chosen["workshop"]["capacity"]
        if remaining > cap:
            lot_q = min(cap, max(60, math.ceil(remaining / 2)))
        elif len(chunks) == 0 and len(candidates) > 1 and remaining >= 120:
            lot_q = min(cap, math.ceil(remaining / 2))
        else:
            lot_q = remaining

        chunks.append(
            {
                "target_qty": lot_q,
                "preferred_order": [chosen["workshop"]["id"]]
                + [
                    st["workshop"]["id"]
                    for st in pool
                    if st["workshop"]["id"] != chosen["workshop"]["id"]
                    and st["workshop"]["capacity"] >= lot_q
                ],
            }
        )
        used_ids.add(chosen["workshop"]["id"])
        remaining -= lot_q
    return chunks
