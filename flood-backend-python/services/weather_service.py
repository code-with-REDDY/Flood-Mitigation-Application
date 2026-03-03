"""
FloodGuard – Simulated Weather API Service
Simulates Open-Meteo / IMD weather forecast data for each zone.
Production swap: call real API with zone lat/lng.
"""

import random
from datetime import datetime, timezone, timedelta


def _simulate_weather(lat: float, lng: float, seed: int = 0) -> dict:
    rng = random.Random(seed + int(datetime.now().hour))

    conditions = rng.choice(["Heavy Rain", "Moderate Rain", "Partly Cloudy", "Overcast", "Clear"])
    temp = round(rng.uniform(24, 36), 1)
    humidity = round(rng.uniform(60, 98), 1)
    wind_speed = round(rng.uniform(5, 45), 1)
    pressure = round(rng.uniform(990, 1015), 1)
    visibility = round(rng.uniform(0.5, 10), 1)

    # 24‑h forecast (6 slots × 4h intervals)
    forecast = []
    base_rain = rng.uniform(0, 80)
    for i in range(6):
        ts = datetime.now(timezone.utc) + timedelta(hours=i * 4)
        rain = round(max(0, base_rain + rng.uniform(-20, 30)), 1)
        forecast.append({
            "time": ts.isoformat(),
            "label": ts.strftime("%H:%M"),
            "rainfall_mm": rain,
            "temp_c": round(temp + rng.uniform(-2, 2), 1),
            "condition": conditions if rain > 10 else "Partly Cloudy",
        })

    return {
        "lat": lat,
        "lng": lng,
        "condition": conditions,
        "temperature_c": temp,
        "humidity_pct": humidity,
        "wind_speed_kmh": wind_speed,
        "pressure_hpa": pressure,
        "visibility_km": visibility,
        "forecast_24h": forecast,
        "source": "Simulated IMD / Open-Meteo",
        "fetchedAt": datetime.now(timezone.utc).isoformat(),
    }


def get_weather_for_zone(zone_id: str, lat: float, lng: float) -> dict:
    seed = sum(ord(c) for c in zone_id)
    weather = _simulate_weather(lat, lng, seed)
    return {"zoneId": zone_id, **weather}


def get_all_weather(zones: list[dict]) -> list[dict]:
    return [get_weather_for_zone(z["id"], z["lat"], z["lng"]) for z in zones]
