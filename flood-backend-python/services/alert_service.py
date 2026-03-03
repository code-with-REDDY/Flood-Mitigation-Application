"""
FloodGuard – Alert Service
Generates, stores, and manages automated flood alerts triggered by risk engine.
"""

import uuid
from datetime import datetime, timezone
from collections import deque

# In-memory alert log — production: replace with Redis / PostgreSQL
_alert_log: deque = deque(maxlen=200)

# Track previous risk per zone to detect state transitions
_prev_risk: dict[str, str] = {}

SEVERITY = {
    "HIGH":   {"level": "CRITICAL", "prefix": "CRITICAL",  "priority": 1},
    "MEDIUM": {"level": "WARNING",  "prefix": "WARNING",   "priority": 2},
    "SAFE":   {"level": "INFO",     "prefix": "RESOLVED",  "priority": 3},
}


def _create_alert(zone: dict, risk: str, message: str) -> dict:
    sev = SEVERITY.get(risk, SEVERITY["SAFE"])
    return {
        "id": str(uuid.uuid4()),
        "zoneId": zone.get("zoneId", zone.get("id")),
        "zoneName": zone.get("name"),
        "risk": risk,
        "severity": sev["level"],
        "priority": sev["priority"],
        "prefix": sev["prefix"],
        "message": message,
        "waterLevel": zone.get("level"),
        "rainfall": zone.get("rainfall"),
        "trend": zone.get("trend"),
        "dangerIndex": zone.get("dangerIndex"),
        "hoursToCritical": zone.get("hoursToCritical"),
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "acknowledged": False,
        "acknowledgedAt": None,
        "source": "IoT + ML Risk Engine",
    }


def process_alerts(zones: list[dict]) -> list[dict]:
    """Compare current risk state vs previous; create alerts on changes and ongoing HIGH."""
    new_alerts = []

    for zone in zones:
        zone_id = zone.get("zoneId", zone.get("id"))
        current = zone.get("risk", "SAFE")
        prev = _prev_risk.get(zone_id)
        transitioned = prev is not None and prev != current
        _prev_risk[zone_id] = current

        level = zone.get("level", 0)
        fill = zone.get("fillPct", 0)
        htc = zone.get("hoursToCritical")

        if current == "HIGH":
            if transitioned:
                msg = f"ESCALATED: {zone['name']} upgraded to Critical — Level {level}m ({fill}% capacity)."
            else:
                htc_str = f"Overflow in approx. {htc}h." if htc is not None else "Overflow imminent."
                msg = (
                    f"CRITICAL: {zone['name']} water at {level}m ({fill}% capacity). "
                    f"{htc_str} Immediate evacuation required."
                )
            new_alerts.append(_create_alert(zone, "HIGH", msg))

        elif transitioned and current == "MEDIUM":
            msg = (
                f"WARNING: {zone['name']} rising to {level}m. "
                "Advisory issued — monitor closely."
            )
            new_alerts.append(_create_alert(zone, "MEDIUM", msg))

        elif transitioned and current == "SAFE" and prev and prev != "SAFE":
            msg = f"RESOLVED: {zone['name']} conditions normalised. Level at {level}m."
            new_alerts.append(_create_alert(zone, "SAFE", msg))

    # Prepend newest
    for alert in reversed(new_alerts):
        _alert_log.appendleft(alert)

    return new_alerts


def get_alerts(limit: int = 50, risk: str | None = None, acknowledged: bool | None = None) -> list[dict]:
    filtered = list(_alert_log)
    if risk:
        filtered = [a for a in filtered if a["risk"] == risk.upper()]
    if acknowledged is not None:
        filtered = [a for a in filtered if a["acknowledged"] == acknowledged]
    return filtered[:limit]


def acknowledge_alert(alert_id: str) -> dict | None:
    for alert in _alert_log:
        if alert["id"] == alert_id:
            alert["acknowledged"] = True
            alert["acknowledgedAt"] = datetime.now(timezone.utc).isoformat()
            return alert
    return None


def clear_alerts() -> dict:
    _alert_log.clear()
    return {"cleared": True}


def get_stats() -> dict:
    alerts = list(_alert_log)
    return {
        "total": len(alerts),
        "critical": sum(1 for a in alerts if a["risk"] == "HIGH"),
        "warning": sum(1 for a in alerts if a["risk"] == "MEDIUM"),
        "info": sum(1 for a in alerts if a["risk"] == "SAFE"),
        "unacknowledged": sum(1 for a in alerts if not a["acknowledged"]),
    }
