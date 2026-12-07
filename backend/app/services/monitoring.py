"""Put the pieces together: stored readings -> model -> score/status -> alerts."""
from sqlalchemy.orm import Session

from app import config, crud
from app.ml.predict import MIN_READINGS, FilterHealthPredictor, NotEnoughHistory
from app.schemas import Alert, HealthReport
from app.services.alerting import check_alerts, check_dust_alerts, is_persistently_anomalous
from app.services.health_score import compute_status


def evaluate(db: Session, predictor: FilterHealthPredictor,
             extractor_id: str) -> tuple[HealthReport | None, list[Alert]]:
    """Returns (report, alerts). The report is None while the filter is still warming up,
    but dust alerts still work then, because they need no model."""
    history = crud.recent_readings(db, extractor_id, MIN_READINGS)
    flags = crud.recent_anomaly_flags(db, extractor_id, config.ANOMALY_WINDOW)
    pm25 = [r.pm25_out for r in history]

    try:
        report = predictor.assess(history)
    except NotEnoughHistory:
        alerts = check_dust_alerts(extractor_id, history[-1].timestamp, pm25) if history else []
        return None, alerts

    # The raw per-reading flag flickers (we saw that), so the report uses the PERSISTENT state.
    persistent = is_persistently_anomalous(flags)
    report = report.model_copy(update={
        "is_anomalous": persistent,
        "status": compute_status(report.predicted_hours_remaining, persistent),
    })
    return report, check_alerts(report, pm25, flags)