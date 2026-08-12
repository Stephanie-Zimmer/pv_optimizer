"""Optimierung von Verbraucherbetrieb an PV-Erzeugung anpassen.

Der Optimierer verwendet:
- Großverbraucher aus der Konsumentenliste
- deren Leistungsbedarf pro Stunde
- geplante Laufzeiten bzw. Fertigstellungszeitpunkte
- die erwartete PV-Erzeugung pro Stunde

Ziel ist es, den Verbrauch so zu verteilen, dass möglichst wenig Strom ins Netz
 eingespeist wird.
"""

from __future__ import annotations

from copy import deepcopy
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple


def _to_float(value: Any, default: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _parse_time(value: str) -> int:
    if not value:
        return 0
    text = str(value).strip()
    if ":" in text:
        hour_text, minute_text = text.split(":", 1)
        return int(hour_text) * 60 + int(minute_text)
    return int(text) * 60


def _clamp(value: float, minimum: float, maximum: float) -> float:
    return max(minimum, min(maximum, value))


def optimize_consumers(
    consumers: List[Dict[str, Any]],
    pv_generation_kw: List[float],
    horizon_hours: int = 24,
    start_hour: int = 0,
    preferred_end_times: Optional[List[Tuple[str, str]]] = None,
) -> Dict[str, Any]:
    """Plant Verbraucher so, dass sie möglichst mit PV-Erzeugung zusammenfallen.

    Jeder Verbraucher bekommt ein Profil mit einer Startzeit und einer Laufzeit.
    Die einfache Strategie ist:
    1. Verbraucher mit frühest möglichem Start an den Stunden mit hoher PV-Erzeugung platzieren.
    2. Falls eine Fertigstellung gefordert ist, den Betrieb so nach hinten verschieben, dass die Frist eingehalten wird.
    3. Überschuss ins Netz vermeiden, indem der Verbrauch nur dann erhöht wird, wenn PV verfügbar ist.
    """
    if horizon_hours <= 0:
        raise ValueError("horizon_hours muss größer als 0 sein")

    if len(pv_generation_kw) < horizon_hours:
        pv_generation_kw = pv_generation_kw + [0.0] * (horizon_hours - len(pv_generation_kw))

    if preferred_end_times is None:
        preferred_end_times = []

    schedule: List[Dict[str, Any]] = []
    load_profile = [0.0] * horizon_hours

    for consumer in consumers:
        power_kw = _to_float(consumer.get("power_kw") or consumer.get("consumption_kw"), 0.0)
        duration_hours = int(consumer.get("duration_hours") or consumer.get("duration") or 1)
        if duration_hours <= 0:
            duration_hours = 1

        requested_end = None
        if consumer.get("finish_time"):
            requested_end = _parse_time(str(consumer.get("finish_time")))
        elif consumer.get("end_time"):
            requested_end = _parse_time(str(consumer.get("end_time")))

        if requested_end is not None and requested_end < start_hour * 60:
            requested_end = None

        # Fallback: wenn kein Endzeitpunkt gegeben ist, wird der Verbraucher möglichst sofort geplant.
        if requested_end is None:
            requested_end = start_hour * 60 + duration_hours * 60

        earliest_start_minute = start_hour * 60
        latest_start_minute = max(earliest_start_minute, requested_end - duration_hours * 60)

        best_start_minute = earliest_start_minute
        best_score = None

        candidate_step = 60
        latest_candidate = min(latest_start_minute, horizon_hours * 60 - duration_hours * 60)
        for candidate_start in range(earliest_start_minute, int(latest_candidate) + 1, candidate_step):
            if candidate_start + duration_hours * 60 > horizon_hours * 60:
                continue
            score = 0.0
            start_hour_index = candidate_start // 60
            for offset in range(duration_hours):
                hour_index = start_hour_index + offset
                if hour_index < 0 or hour_index >= horizon_hours:
                    continue
                available_pv = pv_generation_kw[hour_index]
                demand = power_kw
                # Maximiere PV-Erzeugung: score negativ für hohe PV
                score -= available_pv
            if best_score is None or score < best_score:
                best_score = score
                best_start_minute = candidate_start

        best_start_hour = best_start_minute // 60
        if best_start_hour + duration_hours > horizon_hours:
            best_start_hour = max(start_hour, horizon_hours - duration_hours)

        for offset in range(duration_hours):
            hour_index = best_start_hour + offset
            if hour_index < 0 or hour_index >= horizon_hours:
                continue
            load_profile[hour_index] += power_kw

        schedule.append(
            {
                "name": consumer.get("name", "Consumer"),
                "power_kw": power_kw,
                "duration_hours": duration_hours,
                "start_hour": best_start_hour,
                "finish_hour": best_start_hour + duration_hours,
                "requested_finish_time": consumer.get("finish_time") or consumer.get("end_time"),
            }
        )

    net_load = []
    for hour_index in range(horizon_hours):
        net_load.append(load_profile[hour_index] - pv_generation_kw[hour_index])

    return {
        "schedule": schedule,
        "load_profile_kw": load_profile,
        "net_load_kw": net_load,
        "grid_import_kw": [max(0.0, value) for value in net_load],
        "grid_export_kw": [max(0.0, -value) for value in net_load],
        "pv_generation_kw": pv_generation_kw,
        "total_pv_generation_kwh": sum(pv_generation_kw),
        "total_consumer_demand_kwh": sum(load_profile),
    }


def optimize_from_plan(plan: Dict[str, Any], pv_generation_kw: List[float]) -> Dict[str, Any]:
    """Erzeugt aus einem Plan-Dict eine Optimierung."""
    consumers = plan.get("consumers") or []
    horizon_hours = int(plan.get("horizon_hours") or 24)
    start_hour = int(plan.get("start_hour") or 0)
    preferred_end_times = plan.get("preferred_end_times") or []
    return optimize_consumers(consumers, pv_generation_kw, horizon_hours=horizon_hours, start_hour=start_hour, preferred_end_times=preferred_end_times)
