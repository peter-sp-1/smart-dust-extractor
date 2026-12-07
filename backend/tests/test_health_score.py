from app.schemas import HealthStatus
from app.services.health_score import compute_health_score, compute_status


def test_score_is_clamped_between_0_and_100():
    assert compute_health_score(-5) == 0
    assert compute_health_score(10_000) == 100


def test_score_falls_as_hours_fall():
    assert compute_health_score(100) > compute_health_score(40)


def test_status_boundaries():
    assert compute_status(120) == HealthStatus.GOOD
    assert compute_status(72) == HealthStatus.FAIR            # boundary belongs to the worse status
    assert compute_status(60) == HealthStatus.FAIR
    assert compute_status(48) == HealthStatus.NEEDS_MAINTENANCE
    assert compute_status(10) == HealthStatus.NEEDS_MAINTENANCE


def test_anomaly_prevents_good_status():
    assert compute_status(120, is_anomalous=True) == HealthStatus.FAIR


def test_anomaly_does_not_hide_maintenance_need():
    assert compute_status(20, is_anomalous=True) == HealthStatus.NEEDS_MAINTENANCE