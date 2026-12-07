"""
Prediction: load the saved models ONCE, then turn a window of recent readings into a HealthReport.

LEARNING GOAL: training and predicting are different jobs. Training happens rarely, offline.
Predicting happens on every request, so we load the models once at start-up (not per request)
and reuse the same feature code that training used. If features were computed differently here
than in training, predictions would silently be wrong ("train/serve skew").
"""
from pathlib import Path

import joblib
import pandas as pd

from app.ml.features import DAY, FEATURE_COLUMNS, SENSORS, add_features
from app.schemas import HealthReport, SensorReading
from app.services.health_score import compute_health_score, compute_status

MODEL_DIR = Path(__file__).parent / "models"

# add_features needs a 24h window for the average PLUS another 24h to measure its slope.
MIN_READINGS = 2 * DAY


class NotEnoughHistory(Exception):
    """Raised while a new filter is still 'warming up' (fewer than ~48 h of readings)."""


class FilterHealthPredictor:
    def __init__(self, model_dir: Path = MODEL_DIR):
        self.regressor = joblib.load(model_dir / "filter_life_rf.joblib")
        self.anomaly_model = joblib.load(model_dir / "anomaly_iforest.joblib")

    def flag_reading(self, reading: SensorReading) -> bool:
        """Is this ONE reading unusual? (Used at ingest time; alerting looks at many flags.)"""
        row = pd.DataFrame([{s: getattr(reading, s) for s in SENSORS}])
        return bool(self.anomaly_model.predict(row)[0] == -1)

    def assess(self, readings: list[SensorReading]) -> HealthReport:
        """`readings` = recent readings from ONE extractor, oldest first, 5 minutes apart."""
        if len({r.extractor_id for r in readings}) > 1:
            raise ValueError("All readings must come from the same extractor")
        if len(readings) < MIN_READINGS:
            raise NotEnoughHistory(
                f"Need {MIN_READINGS} readings (about 48 h), got {len(readings)}")

        recent = sorted(readings, key=lambda r: r.timestamp)[-MIN_READINGS:]
        df = pd.DataFrame([r.model_dump() for r in recent])
        df["filter_id"] = 0                      # add_features expects this grouping column
        latest = add_features(df).tail(1)        # exactly one row survives: the newest reading

        hours = max(0.0, float(self.regressor.predict(latest[FEATURE_COLUMNS])[0]))
        is_anomalous = bool(self.anomaly_model.predict(latest[SENSORS])[0] == -1)

        newest = recent[-1]
        return HealthReport(
            extractor_id=newest.extractor_id,
            timestamp=newest.timestamp,
            health_score=compute_health_score(hours),
            status=compute_status(hours, is_anomalous),
            predicted_hours_remaining=round(hours, 1),
            is_anomalous=is_anomalous,
        )