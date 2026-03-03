"""
FloodGuard – IoT Water Level Simulator
Generates realistic, time-varying sensor readings per zone.
Production swap: replace with actual MQTT/HTTP sensor ingestion.
"""

import random
import time
from datetime import datetime, timezone
from data.zones import ZONES

# Mutable state dict keyed by zone id
_state: dict[str, dict] = {}


def _init_state():
    for z in ZONES:
        _state[z["id"]] = {
            "level": z["initialLevel"],
            "trend": 0.0,
            "last_reading": time.time(),
            "online": True,
        }


_init_state()


def _build_reading(zone: dict, state: dict) -> dict:
    level = state["level"]
    critical = zone["criticalThreshold"]
    warning = zone["warningThreshold"]
    capacity = zone["maxCapacity"]

    if level >= critical:
        risk = "HIGH"
    elif level >= warning:
        risk = "MEDIUM"
    else:
        risk = "SAFE"

    # Correlated simulated rainfall (mm)
    rainfall_raw = round(level * 14.5 + random.uniform(0, 12))
    fill_pct = round((level / capacity) * 100, 1)

    # Per-sensor readings with slight variance
    sensors = []
    for i, s in enumerate(zone["sensors"]):
        online = state["online"] if i == 0 else (random.random() > 0.02)
        sensors.append({
            "id": s["id"],
            "name": s["name"],
            "online": online,
            "reading": round(level + random.uniform(-0.3, 0.3), 2),
        })

    return {
        "zoneId": zone["id"],
        "name": zone["name"],
        "subname": zone["subname"],
        "lat": zone["lat"],
        "lng": zone["lng"],
        "radius": zone["radius"],
        "level": level,
        "maxCapacity": capacity,
        "trend": state["trend"],
        "risk": risk,
        "rainfall": f"{rainfall_raw}mm",
        "rainfallRaw": rainfall_raw,
        "fillPct": fill_pct,
        "sensors": sensors,
        "population": zone["population"],
        "evacuationRoutes": zone["evacuationRoutes"],
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


def _tick_zone(zone_id: str) -> dict | None:
    state = _state.get(zone_id)
    zone = next((z for z in ZONES if z["id"] == zone_id), None)
    if not state or not zone:
        return None

    noise = (random.random() - 0.48) * 0.24
    baseline = zone["initialLevel"]
    reversion = (baseline - state["level"]) * 0.03
    delta = noise + reversion

    new_level = max(0.0, min(zone["maxCapacity"], state["level"] + delta))
    state["trend"] = round(new_level - state["level"], 3)
    state["level"] = round(new_level, 2)
    state["last_reading"] = time.time()
    state["online"] = random.random() > 0.005

    return _build_reading(zone, state)


def get_all_readings() -> list[dict]:
    """Snapshot of all zones without advancing the simulation."""
    return [_build_reading(z, _state[z["id"]]) for z in ZONES]


def get_zone_reading(zone_id: str) -> dict | None:
    return _tick_zone(zone_id)


def tick_all() -> list[dict]:
    """Advance simulator one tick for all zones."""
    return [_tick_zone(z["id"]) for z in ZONES]
