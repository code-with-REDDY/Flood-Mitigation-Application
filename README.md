# HydraSense — Predictive Flood Risk Monitoring Platform

> **Predict · Prevent · Protect**
>
> A production-grade, real-time flood risk monitoring system powered by IoT sensor simulation, machine learning, and live weather intelligence.

---

## Table of Contents

1. [Overview](#overview)
2. [Architecture](#architecture)
3. [Technology Stack](#technology-stack)
4. [Machine Learning Model](#machine-learning-model)
5. [Project Structure](#project-structure)
6. [Getting Started](#getting-started)
7. [Environment Variables](#environment-variables)
8. [API Reference](#api-reference)
9. [WebSocket Protocol](#websocket-protocol)
10. [Deployment with Docker](#deployment-with-docker)
11. [Screenshots](#screenshots)

---

## Overview

**HydraSense** is a full-stack flood risk monitoring and early-warning platform designed for urban resilience. It ingests simulated IoT water-level sensor data, cross-references real-time weather conditions, and applies a trained Gradient Boosting machine learning model to deliver live, actionable flood risk assessments for multiple geographic zones.

### Key Capabilities

| Capability | Description |
|---|---|
| **Real-time Monitoring** | Live IoT sensor data refreshed every 5 seconds via WebSocket |
| **ML Risk Prediction** | GradientBoostingClassifier with 97.67% cross-validated accuracy |
| **Zonal Weather Intelligence** | 24-hour rainfall forecasts per zone |
| **Automated Alerting** | Threshold-driven escalation with severity tiers (CRITICAL / WARNING / RESOLVED) |
| **Interactive Map** | Leaflet-based zone map with live colour-coded risk markers |
| **Custom Predictor** | Interactive sensor input sliders for on-demand ML inference |

---

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        React Frontend                           │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────────┐   │
│  │Dashboard │  │  Alerts  │  │ Weather  │  │  ML Engine   │   │
│  │ + Map    │  │  Centre  │  │  Intel   │  │  Predictor   │   │
│  └────┬─────┘  └────┬─────┘  └────┬─────┘  └──────┬───────┘   │
│       └─────────────┴─────────────┴────────────────┘           │
│                          API Layer (api.js)                     │
└───────────────────────────┬─────────────────────────────────────┘
                      REST + WebSocket
┌───────────────────────────▼─────────────────────────────────────┐
│                    Python FastAPI Backend                        │
│  ┌──────────────┐  ┌─────────────┐  ┌─────────────────────┐    │
│  │ IoT Simulator│  │ Risk Engine │  │   ML Predictor      │    │
│  │ (5 zones,    │  │ (Danger     │  │   (Gradient Boost   │    │
│  │  12 sensors) │  │  Index)     │  │    Classifier)      │    │
│  └──────────────┘  └─────────────┘  └─────────────────────┘    │
│  ┌──────────────┐  ┌─────────────┐                              │
│  │Alert Service │  │Weather Svc  │                              │
│  │ (deque log)  │  │(Simulated)  │                              │
│  └──────────────┘  └─────────────┘                              │
└─────────────────────────────────────────────────────────────────┘
```

---

## Technology Stack

### Frontend
| Technology | Purpose |
|---|---|
| React 18 | Component-based UI framework |
| React Leaflet | Interactive zone map |
| Axios | HTTP client for REST API |
| WebSocket (native) | Real-time live data streaming |
| CSS Variables | Design system tokens (dark theme) |
| Google Fonts (Inter, Space Grotesk, JetBrains Mono) | Typography |

### Backend
| Technology | Purpose |
|---|---|
| Python 3.11+ | Core runtime |
| FastAPI 0.115 | Async REST API + WebSocket server |
| Uvicorn | ASGI server |
| scikit-learn 1.6 | ML model (GradientBoostingClassifier) |
| NumPy / Pandas | Data processing |
| Pydantic 2 | Request/response validation |
| python-dotenv | Environment configuration |

---

## Machine Learning Model

HydraSense uses a **Gradient Boosting Classifier** trained on synthetically generated sensor data representing real-world flood conditions.

### Why Gradient Boosting?

| Property | Detail |
|---|---|
| **Type** | Ensemble (boosting) — sequential weak learners |
| **Strength** | Handles non-linear feature interactions (e.g. combined effect of rainfall + rising water level) |
| **Robustness** | Resistant to outliers; no feature scaling required |
| **Interpretability** | Feature importance scores available |
| **Accuracy** | 97.67% cross-validated on held-out synthetic data |

### Input Features (7)

| Feature | Unit | Description |
|---|---|---|
| `water_level` | metres | Current sensor-reported water depth |
| `rainfall_mm` | mm/hr | Recent precipitation intensity |
| `trend` | m/h | Rate of water level change |
| `fill_pct` | % | Reservoir / basin fill percentage |
| `humidity` | % | Ambient humidity |
| `temp` | °C | Air temperature |
| `sensor_uptime` | % | Sensor reliability metric |

### Output Classes

| Class | Meaning |
|---|---|
| `SAFE` | No immediate flood risk |
| `MEDIUM` | Elevated risk — monitor closely |
| `HIGH` | Critical flood risk — evacuate |

---

## Project Structure

```
iridescent-viking/
├── flood-backend-python/        # Python FastAPI backend
│   ├── main.py                  # App entry point, all REST endpoints, WebSocket
│   ├── requirements.txt         # Python dependencies
│   ├── Dockerfile               # Backend Docker image
│   ├── .env                     # Environment variables
│   ├── data/
│   │   └── zones.py             # Zone & sensor configuration registry
│   └── services/
│       ├── iot_simulator.py     # Simulated IoT water-level sensor data
│       ├── risk_engine.py       # Rule-based risk evaluation engine
│       ├── ml_predictor.py      # ML model training & inference
│       ├── alert_service.py     # Alert generation, storage & acknowledgment
│       └── weather_service.py   # Simulated weather forecast service
│
├── flood-frontend/              # React frontend
│   ├── public/
│   │   ├── index.html           # HTML entry point
│   │   └── manifest.json        # PWA manifest
│   ├── src/
│   │   ├── App.js               # Root layout — sidebar, topbar, routing
│   │   ├── api.js               # All API calls (REST + WebSocket)
│   │   ├── Icons.js             # 40+ custom SVG icon components
│   │   ├── index.css            # Global design system & CSS variables
│   │   ├── MapView.js           # Leaflet interactive zone map
│   │   ├── AlertBanner.js       # Live alert ticker banner
│   │   ├── RiskPanel.js         # Zone risk status panel
│   │   ├── AlertsPanel.js       # Alert Centre tab
│   │   ├── WeatherPanel.js      # Weather Intelligence tab
│   │   └── MLPanel.js           # ML Engine tab + custom predictor
│   └── package.json
│
├── docker-compose.yml           # Full-stack Docker orchestration
└── README.md                    # This file
```

---

## Getting Started

### Prerequisites

- **Node.js** 18+ and npm
- **Python** 3.11+
- **pip** (Python package manager)

### 1 — Clone the repository

```bash
git clone <your-repo-url>
cd iridescent-viking
```

### 2 — Start the Backend

```bash
cd flood-backend-python

# Create and activate a virtual environment (recommended)
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # macOS / Linux

# Install dependencies
pip install -r requirements.txt

# Start the API server
python -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

The backend will be available at **http://localhost:8000**
Interactive API docs (Swagger UI) at **http://localhost:8000/docs**

### 3 — Start the Frontend

```bash
cd flood-frontend

# Install dependencies
npm install

# Start the development server
npm start
```

The frontend will open automatically at **http://localhost:3000**

---

## Environment Variables

### Backend (`flood-backend-python/.env`)

| Variable | Default | Description |
|---|---|---|
| `REACT_APP_API_URL` | `http://localhost:8000` | Backend REST base URL |
| `REACT_APP_WS_URL` | `ws://localhost:8000/ws` | WebSocket endpoint |

### Frontend (`flood-frontend/.env`)

| Variable | Default | Description |
|---|---|---|
| `REACT_APP_API_URL` | `http://localhost:8000` | Backend REST base URL |
| `REACT_APP_WS_URL` | `ws://localhost:8000/ws` | WebSocket endpoint |

---

## API Reference

All REST endpoints are prefixed with `/api`. Full interactive docs available at `/docs`.

### System

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/health` | Service health check with ML & WS status |

### Dashboard

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/dashboard` | Full state snapshot — zones, alerts, weather, ML info |

### Sensors / IoT

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/sensors` | All zone sensor readings with risk evaluations |
| `GET` | `/api/sensors/{zone_id}` | Single zone live reading |

### Weather

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/weather` | Weather data for all zones |
| `GET` | `/api/weather/{zone_id}` | Weather for a specific zone |

**Zone weather response fields:**

```json
{
  "zoneId": "zone-a",
  "condition": "Heavy Rain",
  "temperature_c": 28.1,
  "humidity_pct": 76.7,
  "wind_speed_kmh": 43.3,
  "forecast_24h": [
    { "time": "...", "label": "08:37", "temp_c": 28.9, "rainfall_mm": 61.1, "condition": "Heavy Rain" }
  ]
}
```

### ML Predictions

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/ml/predict` | On-demand prediction from query params |
| `GET` | `/api/ml/batch` | Predictions for all zones |
| `GET` | `/api/ml/info` | Model metadata and feature importance |

**ML predict query parameters:**

| Param | Type | Required | Description |
|---|---|---|---|
| `water_level` | float | ✅ | Water level in metres (0–15) |
| `rainfall_mm` | float | ✗ | Rainfall in mm/hr (default: 50) |
| `trend` | float | ✗ | Change rate in m/h (default: 0) |
| `fill_pct` | float | ✗ | Basin fill percentage |
| `humidity` | float | ✗ | Humidity % (default: 75) |
| `temp` | float | ✗ | Temperature °C (default: 30) |
| `sensor_uptime` | float | ✗ | Uptime % (default: 98) |

### Alerts

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/alerts` | List alerts (supports `limit`, `risk`, `acknowledged` filters) |
| `PATCH` | `/api/alerts/{id}/acknowledge` | Acknowledge a specific alert |
| `DELETE` | `/api/alerts` | Clear all alerts |
| `GET` | `/api/alerts/stats` | Alert summary statistics |

---

## WebSocket Protocol

Connect to `ws://localhost:8000/ws` for real-time push updates.

### Message Types

#### `INITIAL_STATE` — sent immediately on connection
```json
{
  "type": "INITIAL_STATE",
  "timestamp": "2026-03-02T08:46:40Z",
  "data": { "zones": [...], "summary": {...} },
  "alerts": [...]
}
```

#### `LIVE_UPDATE` — broadcast every 5 seconds
```json
{
  "type": "LIVE_UPDATE",
  "timestamp": "2026-03-02T08:46:45Z",
  "data": { "zones": [...], "summary": {...} },
  "newAlerts": [...],
  "connectedClients": 1
}
```

---

## Deployment with Docker

HydraSense includes a complete `docker-compose.yml` for one-command full-stack deployment.

```bash
# Build and start both services
docker-compose up --build

# Run in background
docker-compose up --build -d

# Stop all services
docker-compose down
```

| Service | Container Port | Host Port |
|---|---|---|
| Frontend (React) | 80 | 3000 |
| Backend (FastAPI) | 8000 | 8000 |

> **Production note:** For real deployments, replace the simulated IoT and weather services with live API integrations, and configure a PostgreSQL or Redis backend for persistent alert storage.

---

## Zones Monitored

| Zone | Location | Capacity | Population at Risk |
|---|---|---|---|
| Zone A | Adyar River Basin | 10 m | 25,000 |
| Zone B | Velachery Lake | 8 m | 18,000 |
| Zone C | Porur Lake | 12 m | 15,000 |
| Zone D | Pallikaranai Marshland | 9 m | 12,500 |
| Zone E | Tambaram Lowlands | 7 m | 10,000 |

---

*Built with React · FastAPI · scikit-learn · Leaflet*
