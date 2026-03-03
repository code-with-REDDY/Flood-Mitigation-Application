"""
FloodGuard – Flood Risk Engine
Evaluates zone sensor data and computes risk scores, actions, and system summary.
"""

from datetime import datetime, timezone

RISK_META = {
    "HIGH":   {"score": 3, "color": "#ef4444", "label": "CRITICAL", "urgency": "immediate"},
    "MEDIUM": {"score": 2, "color": "#f59e0b", "label": "WARNING",  "urgency": "watch"},
    "SAFE":   {"score": 1, "color": "#10b981", "label": "SAFE",     "urgency": "normal"},
}


def evaluate_zone(reading: dict) -> dict:
    """Enrich a single zone reading with risk metadata, danger index, and actions."""
    risk = reading.get("risk", "SAFE")
    meta = RISK_META.get(risk, RISK_META["SAFE"])

    fill_pct = reading.get("fillPct", 0)
    rainfall_raw = reading.get("rainfallRaw", 0)
    level = reading.get("level", 0)
    trend = reading.get("trend", 0)
    capacity = reading.get("maxCapacity", 10)

    # Composite danger index [0–1]
    danger_index = round((fill_pct * 0.7 + (rainfall_raw / 200) * 30) / 100, 3)

    # Estimated hours until critical threshold
    hours_to_critical = None
    if trend > 0:
        remaining = capacity * 0.8 - level
        if remaining > 0:
            hours_to_critical = round(remaining / (trend * 6), 1)
        else:
            hours_to_critical = 0

    actions = {
        "HIGH": [
            "🚨 Issue immediate evacuation order",
            "📢 Activate public alert system",
            "🚧 Close low-lying access roads",
            "🆘 Deploy emergency response teams",
        ],
        "MEDIUM": [
            "⚠️ Issue advisory to residents",
            "📡 Increase sensor polling frequency",
            "🏗️ Prepare flood barriers",
            "📊 Monitor upstream gauges",
        ],
        "SAFE": [
            "✅ Continue routine monitoring",
            "📋 Schedule sensor maintenance check",
        ],
    }.get(risk, [])

    sensors = reading.get("sensors", [])
    online_sensors = sum(1 for s in sensors if s.get("online", True))

    return {
        **reading,
        "riskMeta": meta,
        "dangerIndex": danger_index,
        "hoursToCritical": hours_to_critical,
        "actions": actions,
        "assessment": {
            "isEmergency": risk == "HIGH",
            "requiresWatch": risk != "SAFE",
            "onlineSensors": online_sensors,
            "totalSensors": len(sensors),
        },
    }


def evaluate_all(readings: list[dict]) -> dict:
    """Evaluate all zones and return enriched data + system summary."""
    assessed = [evaluate_zone(r) for r in readings]

    high_zones   = [z for z in assessed if z["risk"] == "HIGH"]
    medium_zones = [z for z in assessed if z["risk"] == "MEDIUM"]
    safe_zones   = [z for z in assessed if z["risk"] == "SAFE"]

    total_sensors  = sum(z["assessment"]["totalSensors"]  for z in assessed)
    online_sensors = sum(z["assessment"]["onlineSensors"] for z in assessed)

    system_risk = "HIGH" if high_zones else ("MEDIUM" if medium_zones else "SAFE")

    pop_at_risk  = sum(z.get("population", 0) for z in high_zones)
    pop_on_watch = sum(z.get("population", 0) for z in medium_zones)

    avg_level    = round(sum(z["level"] for z in assessed) / len(assessed), 2) if assessed else 0
    avg_rainfall = round(sum(z["rainfallRaw"] for z in assessed) / len(assessed), 1) if assessed else 0

    return {
        "zones": assessed,
        "summary": {
            "systemRisk": system_risk,
            "systemRiskMeta": RISK_META[system_risk],
            "highCount": len(high_zones),
            "mediumCount": len(medium_zones),
            "safeCount": len(safe_zones),
            "totalZones": len(assessed),
            "totalSensors": total_sensors,
            "onlineSensors": online_sensors,
            "sensorUptime": round((online_sensors / total_sensors * 100), 1) if total_sensors else 100,
            "populationAtRisk": pop_at_risk,
            "populationOnWatch": pop_on_watch,
            "criticalZones": [z["name"] for z in high_zones],
            "avgWaterLevel": avg_level,
            "avgRainfall": avg_rainfall,
            "lastEvaluated": datetime.now(timezone.utc).isoformat(),
        },
    }
