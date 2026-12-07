from datetime import datetime

from app.config import ANOMALY_WINDOW, PM_AVG_READINGS
from app.schemas import AlertSeverity, HealthStatus, HealthReport
from app.services.alerting import check_alerts


def make_report(hours: float) -> HealthReport:
    return HealthReport(extractor_id="e1", timestamp=datetime(2026, 12, 6), health_score=50,
                        status=HealthStatus.FAIR, predicted_hours_remaining=hours,
                        is_anomalous=False)


QUIET_PM = [0.3] * PM_AVG_READINGS
NO_FLAGS = [False] * ANOMALY_WINDOW


def test_healthy_filter_raises_nothing():
    assert check_alerts(make_report(100), QUIET_PM, NO_FLAGS) == []


def test_maintenance_warning_then_critical():
    warn = check_alerts(make_report(40), QUIET_PM, NO_FLAGS)
    crit = check_alerts(make_report(10), QUIET_PM, NO_FLAGS)
    assert [a.severity for a in warn] == [AlertSeverity.WARNING]
    assert [a.severity for a in crit] == [AlertSeverity.CRITICAL]


def test_single_pm_spike_does_not_alert_but_sustained_dust_does():
    spike = [0.3] * (PM_AVG_READINGS - 1) + [30.0]   # average ~5.2 -> warning only
    assert all(a.severity != AlertSeverity.CRITICAL for a in check_alerts(make_report(100), spike, NO_FLAGS))
    sustained = [20.0] * PM_AVG_READINGS
    assert check_alerts(make_report(100), sustained, NO_FLAGS)[0].severity == AlertSeverity.CRITICAL


def test_anomaly_needs_persistence():
    one_blip = [False] * (ANOMALY_WINDOW - 1) + [True]
    assert check_alerts(make_report(100), QUIET_PM, one_blip) == []
    flickering = ([True, False, False] * ANOMALY_WINDOW)[:ANOMALY_WINDOW]   # 33% flagged
    assert len(check_alerts(make_report(100), QUIET_PM, flickering)) == 1


def test_no_alert_before_enough_history():
    assert check_alerts(make_report(100), [50.0] * (PM_AVG_READINGS - 1), [True] * (ANOMALY_WINDOW - 1)) == []