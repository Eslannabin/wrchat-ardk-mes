"""Horloge ouvrée (Dimanche–Jeudi, 08:00–16:00, week-end Vendredi/Samedi)."""
from datetime import datetime, timedelta

from simulator.config import WEEKEND_DAYS, WORK_END_HOUR, WORK_START_HOUR


def snap_to_work_time(ts: datetime) -> datetime:
    """Aligne un timestamp sur le prochain créneau ouvré si nécessaire."""
    while ts.weekday() in WEEKEND_DAYS:
        ts = (ts + timedelta(days=1)).replace(
            hour=WORK_START_HOUR, minute=0, second=0, microsecond=0
        )
    if ts.hour < WORK_START_HOUR:
        ts = ts.replace(hour=WORK_START_HOUR, minute=0, second=0, microsecond=0)
    elif ts.hour >= WORK_END_HOUR:
        ts = (ts + timedelta(days=1)).replace(
            hour=WORK_START_HOUR, minute=0, second=0, microsecond=0
        )
        while ts.weekday() in WEEKEND_DAYS:
            ts = (ts + timedelta(days=1)).replace(
                hour=WORK_START_HOUR, minute=0, second=0, microsecond=0
            )
    return ts


def add_working_minutes(ts: datetime, minutes: float) -> datetime:
    """Ajoute des minutes productives en sautant les nuits et week-ends."""
    remaining = max(0.0, minutes)
    cur = snap_to_work_time(ts)
    while remaining > 1e-9:
        end_of_shift = cur.replace(
            hour=WORK_END_HOUR, minute=0, second=0, microsecond=0
        )
        avail = (end_of_shift - cur).total_seconds() / 60.0
        if remaining <= avail:
            return cur + timedelta(minutes=remaining)
        remaining -= avail
        cur = snap_to_work_time(end_of_shift)
    return cur


def add_working_hours(ts: datetime, hours: float) -> datetime:
    """Ajoute des heures productives."""
    return add_working_minutes(ts, hours * 60.0)


def working_hours_between(t1: datetime, t2: datetime) -> float:
    """Calcule le nombre d'heures ouvrées entre t1 et t2."""
    if t2 <= t1:
        return 0.0
    cur = snap_to_work_time(t1)
    end = snap_to_work_time(t2)
    if end <= cur:
        return 0.0
    total_min = 0.0
    while cur.date() < end.date():
        end_of_shift = cur.replace(
            hour=WORK_END_HOUR, minute=0, second=0, microsecond=0
        )
        total_min += max(0.0, (end_of_shift - cur).total_seconds() / 60.0)
        cur = snap_to_work_time(end_of_shift)
    if cur < end:
        total_min += (end - cur).total_seconds() / 60.0
    return round(total_min / 60.0, 2)
