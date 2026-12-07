"""
Alert rules: decide WHEN a human should be told something.
"""
from datetime import datetime

from app import config
from app.schemas import Alert, AlertSeverity, HealthReport


def _alert(extractor_id: str, timestamp: datetime, severity: AlertSeverity, message: str) -> Alert:
    return Alert(extractor_id=extractor_id, timestamp=timestamp, severity=severity, message=message)


def is_persistently_anomalous(recent_anomaly_flags: list[bool]) -> bool:
    """True if enough of the last few hours were flagged. Needs a full window of flags."""
    if len(recent_anomaly_flags) < config.ANOMALY_WINDOW:
        return False
    window = recent_anomaly_flags[-config.ANOMALY_WINDOW:]
    return sum(window) / len(window) >= config.ANOMALY_FRACTION


def check_dust_alerts(extractor_id: str, timestamp: datetime, recent_pm25_out: list[float]) -> list[Alert]:
    """Dust rule. Needs NO model, so it works from the very first minutes of a new filter."""
    if len(recent_pm25_out) < config.PM_AVG_READINGS:
        return []
    window = recent_pm25_out[-config.PM_AVG_READINGS:]
    avg = sum(window) / len(window)
    if avg >= config.PM25_CRITICAL:
        return [_alert(extractor_id, timestamp, AlertSeverity.CRITICAL,
                       f"Outlet PM2.5 averaging {avg:.1f} ug/m3 (limit {config.PM25_CRITICAL:.0f}). "
                       "Check for a torn or bypassed filter.")]
    if avg >= config.PM25_WARNING:
        return [_alert(extractor_id, timestamp, AlertSeverity.WARNING,
                       f"Outlet PM2.5 elevated: averaging {avg:.1f} ug/m3.")]
    return []


def check_alerts(
    report: HealthReport,
    recent_pm25_out: list[float],
    recent_anomaly_flags: list[bool],
) -> list[Alert]:
    """All rules. `recent_*` lists are the latest readings for this extractor, oldest first."""
    alerts: list[Alert] = []
    eid, ts = report.extractor_id, report.timestamp

    # 1) Filter nearing end of life
    hours = report.predicted_hours_remaining
    if hours <= config.CRITICAL_MAINTENANCE_HOURS:
        alerts.append(_alert(eid, ts, AlertSeverity.CRITICAL,
                             f"Filter replacement needed now: about {hours:.0f} h of life left."))
    elif hours <= config.NEEDS_MAINTENANCE_HOURS:
        alerts.append(_alert(eid, ts, AlertSeverity.WARNING,
                             f"Schedule filter replacement: about {hours:.0f} h of life left."))

    # 2) Dust leaving the extractor
    alerts += check_dust_alerts(eid, ts, recent_pm25_out)

    # 3) Persistent unusual behaviour (bearing wear, torn filter, ...)
    if is_persistently_anomalous(recent_anomaly_flags):
        window = recent_anomaly_flags[-config.ANOMALY_WINDOW:]
        alerts.append(_alert(eid, ts, AlertSeverity.WARNING,
                             f"Unusual sensor behaviour in {sum(window) / len(window):.0%} of the last "
                             f"{config.ANOMALY_WINDOW * 5 // 60} h. Inspect motor and filter."))
    return alerts