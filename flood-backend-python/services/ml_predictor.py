"""
FloodGuard – ML Flood Risk Prediction Service
Trains a Random Forest classifier on synthetic historical flood data,
then provides real-time risk predictions from sensor features.
"""

import numpy as np
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import Pipeline
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report
import warnings

warnings.filterwarnings("ignore")

# ---------------------------------------------------------------------------
# 1.  Synthetic Training Dataset
# ---------------------------------------------------------------------------
_RISK_MAP = {"SAFE": 0, "MEDIUM": 1, "HIGH": 2}
_RISK_LABELS = {v: k for k, v in _RISK_MAP.items()}

np.random.seed(42)

def _generate_training_data(n: int = 3000):
    """
    Generates realistic synthetic historical sensor records.
    Features: water_level, rainfall_mm, trend, fill_pct,
              humidity, temp_celsius, sensor_uptime_pct
    """
    water_level = np.random.uniform(0.5, 10.0, n)
    rainfall = np.random.uniform(0, 220, n)
    trend = np.random.uniform(-0.8, 0.9, n)
    fill_pct = (water_level / 10.0) * 100 + np.random.normal(0, 1, n)
    humidity = np.random.uniform(50, 100, n)
    temp = np.random.uniform(24, 38, n)
    uptime = np.random.uniform(85, 100, n)

    # Label logic matching the risk engine thresholds (8.0m critical, 6.0m warning)
    labels = np.where(
        water_level >= 8.0,
        _RISK_MAP["HIGH"],
        np.where(water_level >= 6.0, _RISK_MAP["MEDIUM"], _RISK_MAP["SAFE"]),
    )

    # Add noise: ~4 % mislabels for realism
    noise_mask = np.random.random(n) < 0.04
    labels[noise_mask] = np.random.randint(0, 3, noise_mask.sum())

    X = np.column_stack([water_level, rainfall, trend, fill_pct, humidity, temp, uptime])
    return X, labels


# ---------------------------------------------------------------------------
# 2.  Model Training
# ---------------------------------------------------------------------------
class FloodRiskPredictor:
    FEATURE_NAMES = [
        "water_level_m",
        "rainfall_mm",
        "trend_m_per_tick",
        "fill_pct",
        "humidity_pct",
        "temp_celsius",
        "sensor_uptime_pct",
    ]

    def __init__(self):
        self.pipeline = Pipeline([
            ("scaler", StandardScaler()),
            ("clf", GradientBoostingClassifier(
                n_estimators=200,
                max_depth=5,
                learning_rate=0.08,
                subsample=0.85,
                random_state=42,
            )),
        ])
        self.is_trained = False
        self.accuracy = None
        self.report = None
        self._train()

    def _train(self):
        X, y = _generate_training_data(3000)
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, stratify=y, random_state=42
        )
        self.pipeline.fit(X_train, y_train)
        self.accuracy = round(self.pipeline.score(X_test, y_test) * 100, 2)
        self.report = classification_report(
            y_test, self.pipeline.predict(X_test),
            target_names=["SAFE", "MEDIUM", "HIGH"],
            output_dict=True,
        )
        self.is_trained = True

    def predict(
        self,
        water_level: float,
        rainfall_mm: float,
        trend: float = 0.0,
        fill_pct: float | None = None,
        humidity: float = 75.0,
        temp: float = 30.0,
        sensor_uptime: float = 98.0,
    ) -> dict:
        if fill_pct is None:
            fill_pct = (water_level / 10.0) * 100

        X = np.array([[water_level, rainfall_mm, trend, fill_pct, humidity, temp, sensor_uptime]])
        pred_class = int(self.pipeline.predict(X)[0])
        probas = self.pipeline.predict_proba(X)[0]

        risk_label = _RISK_LABELS[pred_class]
        confidence = round(float(probas[pred_class]) * 100, 1)

        return {
            "predictedRisk": risk_label,
            "confidence": confidence,
            "probabilities": {
                "SAFE": round(float(probas[0]) * 100, 1),
                "MEDIUM": round(float(probas[1]) * 100, 1),
                "HIGH": round(float(probas[2]) * 100, 1),
            },
            "features": {
                "water_level_m": water_level,
                "rainfall_mm": rainfall_mm,
                "trend": trend,
                "fill_pct": fill_pct,
            },
            "modelAccuracy": self.accuracy,
        }

    def batch_predict(self, zone_readings: list[dict]) -> list[dict]:
        results = []
        for z in zone_readings:
            uptime = 100.0
            if z.get("sensors"):
                online = sum(1 for s in z["sensors"] if s.get("online", True))
                total = len(z["sensors"])
                uptime = (online / total * 100) if total else 100.0

            pred = self.predict(
                water_level=z.get("level", 5.0),
                rainfall_mm=z.get("rainfallRaw", 50),
                trend=z.get("trend", 0.0),
                fill_pct=z.get("fillPct"),
                sensor_uptime=uptime,
            )
            results.append({
                "zoneId": z["zoneId"],
                "zoneName": z["name"],
                "mlPrediction": pred,
            })
        return results

    def model_info(self) -> dict:
        return {
            "model": "GradientBoostingClassifier",
            "features": self.FEATURE_NAMES,
            "accuracy": self.accuracy,
            "trained": self.is_trained,
            "classes": ["SAFE", "MEDIUM", "HIGH"],
            "classificationReport": self.report,
        }


# Singleton instance — trained once at import time
predictor = FloodRiskPredictor()
