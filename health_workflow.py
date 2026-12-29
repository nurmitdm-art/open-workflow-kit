"""Offline, fictional reference for a privacy-conscious wearable workflow.

No vendor APIs, storage, network access, clinical scoring or device calibration.
Every selected number retains its provenance; missing information is not zero.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from math import isfinite
from statistics import median
from typing import Iterable, Mapping

UTC = timezone.utc
# Canonical units and broad plausibility bounds, NOT clinical reference ranges.
METRICS = {
    "steps": ("count", 0, 1000000),
    "sleep_minutes": ("min", 0, 1440),
    "hrv_ms": ("ms", 0, 5000),
    "resting_hr": ("bpm", 0, 300),
    "pulse": ("bpm", 0, 300),
    "active_minutes": ("min", 0, 1440),
    "distance_km": ("km", 0, 1000),
}
DAILY_METRICS = {"steps", "sleep_minutes", "hrv_ms", "resting_hr", "active_minutes", "distance_km"}
COVERAGE = {"complete", "day_so_far"}
DEFAULT_EXPORT = frozenset({"steps", "sleep_minutes"})


@dataclass(frozen=True)
class Observation:
    metric: str
    day: date
    value: float
    unit: str
    source: str
    observed_at: datetime
    fetched_at: datetime
    coverage: str


def aware(t: datetime) -> bool:
    return isinstance(t, datetime) and t.tzinfo is not None and t.utcoffset() is not None


def valid(o: Observation, now: datetime, local_tz=UTC) -> bool:
    if not isinstance(o, Observation) or not isinstance(o.metric, str) or o.metric not in METRICS or not aware(now):
        return False
    unit, low, high = METRICS[o.metric]
    if (o.unit != unit or not isinstance(o.source, str) or not o.source.strip()
            or type(o.value) not in (int, float) or not isfinite(o.value) or not low <= o.value <= high
            or not aware(o.observed_at) or not aware(o.fetched_at) or o.coverage not in COVERAGE):
        return False
    today = now.astimezone(local_tz).date()
    if type(o.day) is not date or not o.observed_at <= o.fetched_at <= now or o.day > today:
        return False
    if o.observed_at.astimezone(local_tz).date() != o.day:
        return False
    if o.day < today and o.metric in DAILY_METRICS and o.coverage != "complete":
        return False  # an incomplete past-day total is not a full-day measurement
    if o.metric == "pulse" and now - o.observed_at > timedelta(minutes=90):
        return False  # a live pulse label must never represent an old observation
    if o.day == today and now - o.fetched_at > timedelta(minutes=90):
        return False
    return True


def select_observations(records: Iterable[Observation], now: datetime,
                        preferences: Mapping[str, tuple[str, ...]], local_tz=UTC,
                        retention_days: int = 30) -> dict[tuple[date, str], Observation]:
    """Choose one whole observation per day/metric. Do not sum wearable totals.

    Preferences are explicit; same-source contradictory observations at the same
    measurement time are rejected, and older same-source observations cannot win.
    Only real, fresh, complete or legitimately ongoing-day measurements qualify.
    """
    if not aware(now) or type(retention_days) is not int or not 1 <= retention_days <= 30:
        raise ValueError("aware time and retention between 1 and 30 days required")
    cutoff = now.astimezone(local_tz).date() - timedelta(days=retention_days - 1)
    groups: dict[tuple[date, str, str], list[Observation]] = {}
    for o in records:
        if valid(o, now, local_tz) and o.day >= cutoff:
            groups.setdefault((o.day, o.metric, o.source), []).append(o)
    candidates: dict[tuple[date, str], list[Observation]] = {}
    for (day, metric, _), group in groups.items():
        freshest = max(o.observed_at for o in group)
        same = [o for o in group if o.observed_at == freshest]
        if len({(o.value, o.coverage) for o in same}) != 1:
            continue  # no guessing when a device conflicts with itself
        candidates.setdefault((day, metric), []).append(max(same, key=lambda o: o.fetched_at))
    chosen = {}
    for k, group in candidates.items():
        _, metric = k
        source_order = preferences.get(metric, ())
        if len(set(source_order)) != len(source_order):
            raise ValueError("duplicate source preference")
        rank = {src: i for i, src in enumerate(source_order)}
        # Unlisted sources are deliberately not selected (explicit consent/policy).
        allowed = [o for o in group if o.source in rank]
        if allowed:
            chosen[k] = min(allowed, key=lambda o: rank[o.source])
    return chosen


@dataclass(frozen=True)
class Workout:
    source: str
    kind: str
    start: datetime
    end: datetime
    distance_km: float | None = None


def workout_valid(w: Workout, now: datetime) -> bool:
    return (isinstance(w, Workout) and isinstance(w.source, str) and bool(w.source)
            and isinstance(w.kind, str) and bool(w.kind)
            and aware(w.start) and aware(w.end) and w.start < w.end <= now
            and w.end - w.start <= timedelta(days=1)
            and (w.distance_km is None or (type(w.distance_km) in (float, int)
                 and isfinite(w.distance_km) and 0 <= w.distance_km <= 1000)))


def overlapping(a: Workout, b: Workout) -> bool:
    overlap = max(timedelta(0), min(a.end, b.end) - max(a.start, b.start))
    shortest = min(a.end - a.start, b.end - b.start)
    return overlap >= shortest / 2 or (overlap > timedelta(0) and a.kind == b.kind and abs(a.start - b.start) <= timedelta(minutes=5))


def reconcile_workouts(records: Iterable[Workout], now: datetime, source_order: tuple[str, ...], local_tz=UTC) -> tuple[list[Workout], int]:
    """Conservative overlap rule: retain one record, flag suppressed matches.

    Does not average/merge workout metrics or claim proof of physical identity.
    """
    if not aware(now) or len(set(source_order)) != len(source_order):
        raise ValueError("invalid workout policy")
    cutoff = now.astimezone(local_tz).date() - timedelta(days=29)
    rank = {source: i for i, source in enumerate(source_order)}
    eligible = [w for w in records if workout_valid(w, now) and w.source in rank
                and w.start.astimezone(local_tz).date() >= cutoff]
    selected, suppressed = [], 0
    for w in sorted(eligible, key=lambda x: (rank[x.source], x.start, x.end, x.kind,
                                             x.distance_km if x.distance_km is not None else -1)):
        if any(overlapping(w, other) for other in selected):
            suppressed += 1
        else:
            selected.append(w)
    return sorted(selected, key=lambda w: w.start), suppressed


def personal_reference(chosen: Mapping[tuple[date, str], Observation], metric: str,
                       source: str, today: date) -> dict:
    """An illustrative same-source reference, not a medical threshold/score."""
    values = [o.value for (d, m), o in chosen.items() if m == metric and o.source == source
              and today - timedelta(days=29) <= d < today and o.coverage == "complete"]
    n = len(values)
    state = "collecting" if n < 3 else "provisional" if n < 20 else "established_reference"
    return {"state": state, "count": n, "remaining_to_first_reference": max(0, 3 - n),
            "remaining_to_established_reference": max(0, 20 - n), "median": median(values) if n >= 3 else None}


def allowed_summary(chosen: Mapping[tuple[date, str], Observation], day: date,
                    allow: frozenset[str] = DEFAULT_EXPORT) -> dict:
    """Explicit data-minimization boundary. No raw samples, timestamps or workouts.

    A caller still needs authenticated, approved transport and encrypted storage;
    this demo does neither. Unknown fields in policy are errors, never silently sent.
    """
    if not isinstance(allow, frozenset) or not allow <= METRICS.keys():
        raise ValueError("invalid export allowlist")
    out = {}
    for metric in sorted(allow):
        o = chosen.get((day, metric))
        if o is not None:
            out[metric] = {"value": o.value, "unit": o.unit, "source": o.source, "coverage": o.coverage}
    return {"date": day.isoformat(), "metrics": out}


def movement_context(chosen: Mapping[tuple[date, str], Observation], day: date,
                     step_goal: int | None = None) -> str:
    """Translate data into an optional, non-clinical action tied to an explicit goal."""
    if step_goal is not None and (type(step_goal) is not int or step_goal <= 0):
        raise ValueError("positive optional goal required")
    o = chosen.get((day, "steps"))
    if o is None:
        return "No usable step observation. No conclusion about activity."
    if step_goal is None:
        return "Step observation is available; no goal has been supplied."
    if o.value >= step_goal:
        return "The self-selected step target is recorded as reached."
    return "The device reports fewer steps than the self-selected target so far. If convenient and comfortable, consider a short movement break."


def demo() -> dict:
    # Entire example invented, with no records from an actual person or provider.
    now = datetime(2030, 1, 15, 12, 0, tzinfo=UTC)
    d = now.date(); observed = now - timedelta(minutes=20); fetched = now - timedelta(minutes=2)
    rows = [Observation("steps", d, 3200, "count", "wearable_a", observed, fetched, "day_so_far"),
            Observation("steps", d, 3400, "count", "wearable_b", observed, fetched, "day_so_far"),
            Observation("sleep_minutes", d, 430, "min", "wearable_b", observed, fetched, "complete"),
            Observation("pulse", d, 73, "bpm", "wearable_a", observed, fetched, "day_so_far")]
    for i, value in enumerate((48, 52, 50), 1):
        old = now - timedelta(days=i)
        rows.append(Observation("hrv_ms", old.date(), value, "ms", "wearable_b", old, old, "complete"))
    policy = {"steps": ("wearable_a", "wearable_b"), "sleep_minutes": ("wearable_b",),
              "pulse": ("wearable_a",), "hrv_ms": ("wearable_b",)}
    chosen = select_observations(rows, now, policy)
    a = now - timedelta(hours=2); b = a + timedelta(minutes=30)
    workouts, suppressed = reconcile_workouts([Workout("wearable_a", "walk", a, b, 2.1),
        Workout("wearable_b", "walk", a + timedelta(minutes=1), b + timedelta(minutes=1), 2.2)],
        now, ("wearable_a", "wearable_b"))
    return {"fictional": True, "selected_steps": chosen[(d, "steps")].value,
            "selected_steps_source": chosen[(d, "steps")].source,
            "workouts_retained": len(workouts), "overlaps_suppressed": suppressed,
            "reference": personal_reference(chosen, "hrv_ms", "wearable_b", d),
            "local_context": movement_context(chosen, d, 5000),
            "approved_summary_example": allowed_summary(chosen, d)}


if __name__ == "__main__":
    import json
    print(json.dumps(demo(), indent=2))
