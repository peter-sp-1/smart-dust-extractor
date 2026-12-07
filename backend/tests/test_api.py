from datetime import datetime, timedelta

from app.simulator import ExtractorConfig, simulate_filter_life


def payload(**overrides):
    body = dict(extractor_id="t", timestamp="2026-12-01T00:00:00", pm25_out=0.5, pm10_out=0.9,
                diff_pressure=500, airflow=2900, vibration=2.1, temperature=36)
    body.update(overrides)
    return body


def test_valid_reading_is_accepted(client):
    assert client.post("/readings", json=payload(extractor_id="ok")).status_code == 201


def test_invalid_reading_is_rejected(client):
    assert client.post("/readings", json=payload(airflow=-5)).status_code == 422


def test_unknown_extractor_is_404(client):
    assert client.get("/extractors/nobody/health").status_code == 404


def test_health_says_collecting_data_while_warming_up(client):
    client.post("/readings", json=payload(extractor_id="warm"))
    r = client.get("/extractors/warm/health")
    assert r.status_code == 409
    assert r.json()["detail"]["readings"] == 1


def test_dust_alert_works_even_during_warm_up(client):
    for i in range(6):
        ts = (datetime(2026, 12, 1) + timedelta(minutes=5 * i)).isoformat()
        client.post("/readings", json=payload(extractor_id="dusty", timestamp=ts, pm25_out=25))
    alerts = client.get("/extractors/dusty/alerts").json()
    assert any(a["severity"] == "critical" for a in alerts)


def test_full_flow_then_filter_replacement(client):
    cfg = ExtractorConfig()
    life = simulate_filter_life(cfg, seed=7, inject_faults=False)
    start = datetime(2026, 12, 1)
    for row in life.iloc[:600].itertuples():
        ts = (start + timedelta(minutes=5 * int(row.step))).isoformat()
        r = client.post("/readings", json=payload(
            extractor_id="full", timestamp=ts, pm25_out=row.pm25_out, pm10_out=row.pm10_out,
            diff_pressure=row.diff_pressure, airflow=row.airflow, vibration=row.vibration,
            temperature=row.temperature))
        assert r.status_code == 201

    report = client.get("/extractors/full/health")
    assert report.status_code == 200
    body = report.json()
    assert 0 <= body["health_score"] <= 100
    true_left = life["rul_hours"].iloc[599]
    assert abs(body["predicted_hours_remaining"] - true_left) < 30    # it is a model, not a ruler

    assert client.post("/extractors/full/filter-replaced").status_code == 200
    after = client.get("/extractors/full/health")
    assert after.status_code == 409 and after.json()["detail"]["readings"] == 0