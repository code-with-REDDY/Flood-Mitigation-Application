"""
HydraSense – FastAPI Main Application
Production-ready backend with REST endpoints + WebSocket for real-time updates.
"""

import asyncio
import json
from datetime import datetime, timezone
from contextlib import asynccontextmanager

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel

# ── Services ──────────────────────────────────────────────────────────────────
from services.iot_simulator import get_all_readings, get_zone_reading, tick_all
from services.risk_engine import evaluate_all
from services.ml_predictor import predictor
from services.alert_service import (
    process_alerts, get_alerts, acknowledge_alert, clear_alerts, get_stats
)
from services.weather_service import get_weather_for_zone, get_all_weather
from data.zones import ZONES


# ── WebSocket Connection Manager ───────────────────────────────────────────────
class ConnectionManager:
    def __init__(self):
        self.active: list[WebSocket] = []

    async def connect(self, ws: WebSocket):
        await ws.accept()
        self.active.append(ws)

    def disconnect(self, ws: WebSocket):
        self.active.remove(ws)

    async def broadcast(self, data: dict):
        msg = json.dumps(data)
        disconnected = []
        for ws in self.active:
            try:
                await ws.send_text(msg)
            except Exception:
                disconnected.append(ws)
        for ws in disconnected:
            self.active.remove(ws)


manager = ConnectionManager()


# ── Background real-time tick ──────────────────────────────────────────────────
async def realtime_ticker():
    """Advance the IoT simulator every 5 s and push data to all WS clients."""
    while True:
        await asyncio.sleep(5)
        try:
            readings = tick_all()
            result = evaluate_all(readings)
            ml_preds = predictor.batch_predict(readings)
            new_alerts = process_alerts(result["zones"])

            # Merge ML predictions into zone data
            ml_map = {p["zoneId"]: p["mlPrediction"] for p in ml_preds}
            for zone in result["zones"]:
                zone["mlPrediction"] = ml_map.get(zone["zoneId"])

            payload = {
                "type": "LIVE_UPDATE",
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "data": result,
                "newAlerts": new_alerts,
                "connectedClients": len(manager.active),
            }
            await manager.broadcast(payload)
        except Exception as e:
            print(f"[ticker error] {e}")


# ── App Lifespan ───────────────────────────────────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Warm up ML model on startup
    print("🧠 Training ML model...")
    print(f"   Model accuracy: {predictor.accuracy}%")
    print("HydraSense backend ready.")
    task = asyncio.create_task(realtime_ticker())
    yield
    task.cancel()


# ── FastAPI App ────────────────────────────────────────────────────────────────
app = FastAPI(
    title="HydraSense API",
    description="Production-ready flood risk monitoring platform with ML predictions",
    version="2.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Helper ─────────────────────────────────────────────────────────────────────
def success(data, message: str = "OK"):
    return {"success": True, "message": message, "data": data,
            "timestamp": datetime.now(timezone.utc).isoformat()}


# ══════════════════════════════════════════════════════════════════════════════
#  REST ENDPOINTS
# ══════════════════════════════════════════════════════════════════════════════

# ── Health ─────────────────────────────────────────────────────────────────────
@app.get("/health", tags=["System"])
def health():
    return {
        "status": "healthy",
        "service": "HydraSense API",
        "version": "2.0.0",
        "mlModel": predictor.is_trained,
        "wsClients": len(manager.active),
        "uptime": datetime.now(timezone.utc).isoformat(),
    }


# ── Zones ──────────────────────────────────────────────────────────────────────
@app.get("/api/zones", tags=["Zones"])
def list_zones():
    """All zone definitions."""
    return success(ZONES)


# ── Sensor / IoT Readings ──────────────────────────────────────────────────────
@app.get("/api/sensors", tags=["IoT Sensors"])
def get_all_sensor_data():
    """Latest sensor readings for all zones, with risk evaluation."""
    readings = get_all_readings()
    result = evaluate_all(readings)
    ml_preds = predictor.batch_predict(readings)
    ml_map = {p["zoneId"]: p["mlPrediction"] for p in ml_preds}
    for zone in result["zones"]:
        zone["mlPrediction"] = ml_map.get(zone["zoneId"])
    return success(result)


@app.get("/api/sensors/{zone_id}", tags=["IoT Sensors"])
def get_zone_sensor(zone_id: str):
    """Single zone live reading."""
    reading = get_zone_reading(zone_id)
    if not reading:
        raise HTTPException(status_code=404, detail=f"Zone '{zone_id}' not found")
    from services.risk_engine import evaluate_zone
    assessed = evaluate_zone(reading)
    assessed["mlPrediction"] = predictor.predict(
        water_level=reading["level"],
        rainfall_mm=reading["rainfallRaw"],
        trend=reading["trend"],
        fill_pct=reading["fillPct"],
    )
    return success(assessed)


# ── Weather ────────────────────────────────────────────────────────────────────
@app.get("/api/weather", tags=["Weather"])
def all_weather():
    data = get_all_weather(ZONES)
    return success(data)


@app.get("/api/weather/{zone_id}", tags=["Weather"])
def zone_weather(zone_id: str):
    zone = next((z for z in ZONES if z["id"] == zone_id), None)
    if not zone:
        raise HTTPException(status_code=404, detail="Zone not found")
    data = get_weather_for_zone(zone_id, zone["lat"], zone["lng"])
    return success(data)


# ── ML Predictions ────────────────────────────────────────────────────────────
@app.get("/api/ml/predict", tags=["ML"])
def ml_predict(
    water_level: float = Query(..., ge=0, le=15),
    rainfall_mm: float = Query(50.0, ge=0),
    trend: float = Query(0.0),
    fill_pct: float = Query(None),
    humidity: float = Query(75.0),
    temp: float = Query(30.0),
    sensor_uptime: float = Query(98.0),
):
    """On-demand ML flood risk prediction from raw sensor inputs."""
    result = predictor.predict(
        water_level=water_level,
        rainfall_mm=rainfall_mm,
        trend=trend,
        fill_pct=fill_pct,
        humidity=humidity,
        temp=temp,
        sensor_uptime=sensor_uptime,
    )
    return success(result)


@app.get("/api/ml/batch", tags=["ML"])
def ml_batch_predict():
    """ML predictions for all zones from current IoT readings."""
    readings = get_all_readings()
    result = predictor.batch_predict(readings)
    return success(result)


@app.get("/api/ml/info", tags=["ML"])
def ml_info():
    return success(predictor.model_info())


# ── Alerts ────────────────────────────────────────────────────────────────────
@app.get("/api/alerts", tags=["Alerts"])
def list_alerts(
    limit: int = Query(50, ge=1, le=200),
    risk: str = Query(None),
    acknowledged: bool = Query(None),
):
    alerts = get_alerts(limit=limit, risk=risk, acknowledged=acknowledged)
    return success({"alerts": alerts, "stats": get_stats()})


@app.patch("/api/alerts/{alert_id}/acknowledge", tags=["Alerts"])
def ack_alert(alert_id: str):
    alert = acknowledge_alert(alert_id)
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    return success(alert, "Alert acknowledged")


@app.delete("/api/alerts", tags=["Alerts"])
def del_alerts():
    return success(clear_alerts(), "All alerts cleared")


@app.get("/api/alerts/stats", tags=["Alerts"])
def alert_stats():
    return success(get_stats())


# ── Dashboard Summary ─────────────────────────────────────────────────────────
@app.get("/api/dashboard", tags=["Dashboard"])
def dashboard():
    """Single endpoint for the admin dashboard — full state snapshot."""
    readings = get_all_readings()
    risk_result = evaluate_all(readings)
    ml_preds = predictor.batch_predict(readings)
    ml_map = {p["zoneId"]: p["mlPrediction"] for p in ml_preds}
    for zone in risk_result["zones"]:
        zone["mlPrediction"] = ml_map.get(zone["zoneId"])

    new_alerts = process_alerts(risk_result["zones"])
    weather = get_all_weather(ZONES)

    return success({
        "zones": risk_result["zones"],
        "summary": risk_result["summary"],
        "alerts": get_alerts(limit=20),
        "alertStats": get_stats(),
        "weather": weather,
        "mlModelInfo": {"accuracy": predictor.accuracy, "model": "GradientBoostingClassifier"},
        "newAlerts": new_alerts,
        "connectedClients": len(manager.active),
    })


# ── WebSocket ─────────────────────────────────────────────────────────────────
@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        # Send initial snapshot immediately on connect
        readings = get_all_readings()
        result = evaluate_all(readings)
        ml_preds = predictor.batch_predict(readings)
        ml_map = {p["zoneId"]: p["mlPrediction"] for p in ml_preds}
        for zone in result["zones"]:
            zone["mlPrediction"] = ml_map.get(zone["zoneId"])

        await websocket.send_text(json.dumps({
            "type": "INITIAL_STATE",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "data": result,
            "alerts": get_alerts(limit=20),
            "connectedClients": len(manager.active),
        }))

        while True:
            await websocket.receive_text()  # keep alive / accept client messages
    except WebSocketDisconnect:
        manager.disconnect(websocket)
