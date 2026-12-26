"""Live weather from Open-Meteo (free, no API key). Falls back quietly if offline."""
from __future__ import annotations

import json
import time
import urllib.parse
import urllib.request

from trixie.brain.models import Weather

RAIN_CODES = set(range(51, 68)) | set(range(80, 83)) | set(range(95, 100))  # drizzle, rain, showers, storms
_cache: dict[tuple[float, float], tuple[float, Weather]] = {}


def _get(url: str) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": "Trixie/0.1"})
    with urllib.request.urlopen(req, timeout=6) as r:
        return json.loads(r.read().decode())


def find_city(name: str) -> list[dict]:
    """Search for a city. Returns up to 5 matches like {"label": "Bengaluru, Karnataka, India", "lat": .., "lon": ..}."""
    name = name.strip()
    if len(name) < 2:
        return []
    try:
        data = _get("https://geocoding-api.open-meteo.com/v1/search?" + urllib.parse.urlencode({"name": name, "count": 5}))
    except Exception:
        return []
    return parse_cities(data)


def parse_cities(data: dict) -> list[dict]:
    out = []
    for r in data.get("results", []) or []:
        parts = [r.get("name"), r.get("admin1"), r.get("country")]
        label = ", ".join(dict.fromkeys(p for p in parts if p))  # drops repeats like "Delhi, Delhi"
        out.append({"label": label, "lat": float(r["latitude"]), "lon": float(r["longitude"])})
    return out


def parse_current(data: dict) -> Weather:
    cur = data.get("current", {})
    code = int(cur.get("weather_code", 0) or 0)
    rain = float(cur.get("precipitation", 0) or 0)
    daily_rain = (data.get("daily", {}).get("precipitation_probability_max") or [0])[0] or 0
    return Weather(temp_c=round(float(cur.get("temperature_2m", 26)), 1),
                   raining=code in RAIN_CODES or rain > 0.1 or daily_rain >= 60)


def current(lat: float, lon: float) -> Weather | None:
    """Weather right now (plus today's rain chance). Cached for 30 minutes."""
    key = (round(lat, 2), round(lon, 2))
    hit = _cache.get(key)
    if hit and time.time() - hit[0] < 1800:
        return hit[1]
    try:
        data = _get("https://api.open-meteo.com/v1/forecast?" + urllib.parse.urlencode({
            "latitude": lat, "longitude": lon, "current": "temperature_2m,precipitation,weather_code",
            "daily": "precipitation_probability_max", "forecast_days": 1, "timezone": "auto"}))
    except Exception:
        return None
    w = parse_current(data)
    _cache[key] = (time.time(), w)
    return w
