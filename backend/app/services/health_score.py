"""
Turn model output into something a human can act on: a 0-100 score and a status.

"""
from app import config
from app.schemas import HealthStatus


def compute_health_score(predicted_hours_remaining: float) -> float:
    """0-100. 100 = like new, 0 = replace now. Linear in remaining hours, clamped to the range."""
    score = 100.0 * predicted_hours_remaining / config.NOMINAL_LIFE_HOURS
    return round(max(0.0, min(100.0, score)), 1)


def compute_status(predicted_hours_remaining: float, is_anomalous: bool = False) -> HealthStatus:
    if predicted_hours_remaining <= config.NEEDS_MAINTENANCE_HOURS:
        return HealthStatus.NEEDS_MAINTENANCE
    if predicted_hours_remaining <= config.FAIR_HOURS:
        return HealthStatus.FAIR
    # Plenty of filter life left, but something unusual is happening (bearing, tear...).
    # A machine with an anomaly should never display a reassuring "Good".
    return HealthStatus.FAIR if is_anomalous else HealthStatus.GOOD