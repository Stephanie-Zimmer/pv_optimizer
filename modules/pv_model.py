"""PV-Leistungsmodell.

Dieses Modul verbindet Wetterdaten aus der Wetter-API mit den Basisinformationen
zu PV-Modulen und berechnet daraus die anzunehmende Leistung pro Stunde.
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

try:
    from modules.weather.api import get_weather_for_location, total_capacity_kw
except ModuleNotFoundError:
    weather_module_path = Path(__file__).resolve().with_name("weather.api.py")
    spec = importlib.util.spec_from_file_location("weather_api_module", weather_module_path)
    if spec is None or spec.loader is None:
        raise
    weather_module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = weather_module
    spec.loader.exec_module(weather_module)
    get_weather_for_location = weather_module.get_weather_for_location
    total_capacity_kw = weather_module.total_capacity_kw


def _to_float(value: Any, default: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _normalize_module_info(module_info: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    if not module_info:
        return {}
    return {
        "module_power_w": _to_float(module_info.get("module_power_w") or module_info.get("module_power_wp")),
        "module_count": int(module_info.get("module_count", 0) or 0),
        "tilt_degrees": _to_float(module_info.get("tilt_degrees"), 35.0),
        "orientation": module_info.get("orientation", "Süd"),
        "performance_factor": _to_float(module_info.get("performance_factor"), 0.9),
    }


def calculate_hourly_pv_generation(module_info: Optional[Dict[str, Any]], location: Optional[Dict[str, Any]] = None, weather_data: Optional[Dict[str, Any]] = None, start_date: Optional[str] = None, end_date: Optional[str] = None, timezone: str = "auto") -> Dict[str, Any]:
    """Berechnet die stündliche PV-Leistung aus Wetterdaten und Modulparametern.

    Args:
        module_info: Basisinformationen zu den Modulen (Leistung, Anzahl, Neigung, Ausrichtung).
        location: Standortdaten mit latitude/longitude oder lat/lon.
        weather_data: Optional bereits geladene Wetterdaten. Wenn None, werden diese automatisch geladen.
        start_date: Optional Startdatum für Wetterdaten.
        end_date: Optional Enddatum für Wetterdaten.

    Returns:
        Dict mit Zeitstempeln, installierter Kapazität und stündlicher Leistung.
    """
    normalized_module = _normalize_module_info(module_info)
    module_power_w = normalized_module.get("module_power_w", 0.0)
    module_count = normalized_module.get("module_count", 0)
    performance_factor = normalized_module.get("performance_factor", 0.9)

    total_capacity = total_capacity_kw(module_power_w, module_count)

    if weather_data is None:
        if location is None:
            raise ValueError("Es werden Wetterdaten oder ein Standort benötigt")
        weather_data = get_weather_for_location(location, start_date=start_date, end_date=end_date, timezone=timezone)

    times = weather_data.get("time") or []
    irradiance = weather_data.get("global_radiation") or weather_data.get("shortwave_radiation") or [0.0] * len(times)
    if len(irradiance) != len(times):
        irradiance = irradiance[: len(times)] + [0.0] * max(0, len(times) - len(irradiance))

    power_kw: List[float] = []
    for ghi in irradiance:
        irradiance_value = _to_float(ghi)
        hourly_power_kw = total_capacity * (irradiance_value / 1000.0) * performance_factor
        power_kw.append(max(hourly_power_kw, 0.0))

    return {
        "time": times,
        "total_capacity_kw": total_capacity,
        "power_kw": power_kw,
        "temperature": weather_data.get("temperature") or weather_data.get("temperature_2m") or [None] * len(times),
        "rain_probability": weather_data.get("rain_probability") or weather_data.get("precipitation_probability") or [None] * len(times),
        "module_info": normalized_module,
    }


def estimate_daily_energy_kwh(pv_generation: Dict[str, Any]) -> float:
    """Summiert die stündliche PV-Leistung zu einer Tagesenergie."""
    power_kw = pv_generation.get("power_kw") or []
    return sum(_to_float(value) for value in power_kw)
