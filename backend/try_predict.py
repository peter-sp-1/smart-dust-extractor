"""Replay a brand-new simulated filter (never seen in training) and watch the predictions."""
from datetime import datetime, timedelta

from app.ml.predict import MIN_READINGS, FilterHealthPredictor, NotEnoughHistory
from app.schemas import SensorReading
from app.simulator import ExtractorConfig, simulate_filter_life

cfg = ExtractorConfig()
df = simulate_filter_life(cfg, seed=1005, inject_faults=True)  # training used seeds 0-59
start = datetime(2026, 12, 1)
readings = [
    SensorReading(
        extractor_id="extractor-01",
        timestamp=start + timedelta(minutes=cfg.sample_minutes * int(row.step)),
        pm25_out=row.pm25_out, pm10_out=row.pm10_out, diff_pressure=row.diff_pressure,
        airflow=row.airflow, vibration=row.vibration, temperature=row.temperature,
    )
    for row in df.itertuples()
]

predictor = FilterHealthPredictor()
print(f"{'hours run':>9} {'true left':>10} {'predicted':>10} {'score':>6}  status")
for n in [100, MIN_READINGS, 900, 1200, 1500, 1800, len(readings) - 1]:
    try:
        rep = predictor.assess(readings[:n])
    except NotEnoughHistory as e:
        print(f"{n * 5 / 60:9.0f}  -> {e}")
        continue
    true_left = df["rul_hours"].iloc[n - 1]
    print(f"{n * 5 / 60:9.0f} {true_left:10.1f} {rep.predicted_hours_remaining:10.1f} "
          f"{rep.health_score:6.1f}  {rep.status.value}{'  (ANOMALY)' if rep.is_anomalous else ''}")