"""Wetter-API für Standortdaten.

Dieses Modul nutzt die Open-Meteo-API, um für einen Standort mit Latitude und
Longitude stündliche Wetterdaten abzurufen. Es liefert insbesondere:
- Temperatur
- Globalstrahlung
- Regenwahrscheinlichkeit

Die Daten können direkt für die PV-Bewertung verwendet werden.
"""

from datetime import datetime
import json
import sys
import urllib.parse
import urllib.request


class WeatherAPIError(RuntimeError):
    """Eigene Ausnahme für Fehler bei Wetterabfragen."""


def _http_get(url, timeout=20):
    """Einfache HTTP-GET-Abfrage mit urllib."""
    req = urllib.request.Request(url, headers={"User-Agent": "pv-optimizer/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        status = resp.getcode()
        content = resp.read()
        return status, content


def _format_date(dt: datetime):
    return dt.strftime("%Y-%m-%d")


def _get_hourly_series(hourly_data, *keys):
    for key in keys:
        value = hourly_data.get(key)
        if value is not None:
            return value
    return None


def get_weather_data(lat, lon, start_date=None, end_date=None, timezone="auto"):
    """Lädt Wetterdaten für einen Standort.

    Args:
        lat: Breitengrad
        lon: Längengrad
        start_date: Startdatum im Format YYYY-MM-DD
        end_date: Enddatum im Format YYYY-MM-DD
        timezone: Zeitzone, z. B. "Europe/Berlin" oder "auto"

    Returns:
        Dict mit Zeitstempeln, Temperatur, Globalstrahlung und Regenwahrscheinlichkeit.
    """
    base_url = "https://api.open-meteo.com/v1/forecast"

    if start_date is None:
        start_date = _format_date(datetime.utcnow().date())
    if end_date is None:
        end_date = start_date

    params = {
        "latitude": float(lat),
        "longitude": float(lon),
        "hourly": "temperature_2m,shortwave_radiation,precipitation_probability",
        "start_date": start_date,
        "end_date": end_date,
        "timezone": timezone,
    }
    url = base_url + "?" + urllib.parse.urlencode(params)

    try:
        status, content = _http_get(url)
    except Exception as exc:
        raise WeatherAPIError(f"Wetter-API konnte nicht erreicht werden: {exc}") from exc

    if status != 200:
        raise WeatherAPIError(f"Wetter-API request failed: HTTP {status}")

    try:
        data = json.loads(content.decode("utf-8"))
    except Exception as exc:
        raise WeatherAPIError(f"Ungültige Wetter-API Antwort: {exc}") from exc

    hourly = data.get("hourly") or {}
    times = hourly.get("time") or []
    if not times:
        raise WeatherAPIError("Keine stündlichen Wetterdaten in der Antwort gefunden.")

    temperature = _get_hourly_series(hourly, "temperature_2m") or [None] * len(times)
    global_radiation = _get_hourly_series(
        hourly, "shortwave_radiation", "surface_solar_radiation_downwards"
    ) or [None] * len(times)
    rain_probability = _get_hourly_series(
        hourly, "precipitation_probability", "rain_probability"
    ) or [None] * len(times)

    return {
        "time": times,
        "temperature": temperature,
        "global_radiation": global_radiation,
        "rain_probability": rain_probability,
        # Kompatibilität mit bisherigen Aufrufern
        "temperature_2m": temperature,
        "shortwave_radiation": global_radiation,
        "precipitation_probability": rain_probability,
    }


def get_weather_for_location(location, start_date=None, end_date=None, timezone="auto"):
    """Hilfsfunktion für Standortdaten in Form von dict oder Objekt."""
    if isinstance(location, dict):
        lat = location.get("latitude", location.get("lat"))
        lon = location.get("longitude", location.get("lon"))
    else:
        lat = getattr(location, "latitude", getattr(location, "lat", None))
        lon = getattr(location, "longitude", getattr(location, "lon", None))

    if lat is None or lon is None:
        raise ValueError("Standort muss Latitude und Longitude enthalten")

    return get_weather_data(lat, lon, start_date=start_date, end_date=end_date, timezone=timezone)


def total_capacity_kw(module_power_wp, module_count):
    """Gibt die installierte Kapazität in kW zurück (module_power_wp in Wp)."""
    try:
        return (float(module_power_wp) * int(module_count)) / 1000.0
    except Exception as exc:
        raise ValueError("Ungültige Modulleistung oder Anzahl Module") from exc


def estimate_pv_output(irradiance_list, total_capacity_kw, performance_factor=0.9):
    """Schätzt stündliche PV-Leistung (kW) aus Globalstrahlung.

    Rechnung: PV_kW = total_capacity_kW * (GHI / 1000) * performance_factor
    Dabei ist 1000 W/m2 der angenommene Referenzwert bei STC.
    """
    out = []
    for ghi in irradiance_list:
        try:
            g = float(ghi) if ghi is not None else 0.0
        except Exception:
            g = 0.0
        pv = float(total_capacity_kw) * (g / 1000.0) * float(performance_factor)
        out.append(pv)
    return out


if __name__ == "__main__":
    lat, lon = 52.52, 13.405
    today = _format_date(datetime.utcnow().date())
    try:
        weather = get_weather_data(lat, lon, today, today)
        cap = total_capacity_kw(400, 10)
        est = estimate_pv_output(weather["global_radiation"], cap)
        print("Stunden:", len(weather["time"]))
        print("Beispiel Temperatur [°C]:", weather["temperature"][:3])
        print("Beispiel Regenwahrscheinlichkeit [%]:", weather["rain_probability"][:3])
        print("Beispiel PV[kW]:", est[:5])
    except Exception as exc:
        print("Smoke test fehlgeschlagen (kein Netzwerk?):", exc, file=sys.stderr)
