import { useCallback } from "react";
import { API_URL, getAlerts, getHealth, getReadings } from "../api/client";
import AlertList from "../components/AlertList";
import HealthCard from "../components/HealthCard";
import SensorChart from "../components/SensorChart";
import { usePolling } from "../hooks/usePolling";

// One extractor for now. Later: fetch /extractors and let the user pick.
const EXTRACTOR_ID = "extractor-01";
// Must match DP_LIMIT_PA in backend/app/config.py (later: expose it from the API).
const PRESSURE_LIMIT_PA = 1200;

export default function Dashboard() {
  // useCallback keeps each function's identity stable, which usePolling relies on.
  const fetchHealth = useCallback(() => getHealth(EXTRACTOR_ID), []);
  const fetchAlerts = useCallback(() => getAlerts(EXTRACTOR_ID), []);
  const fetchReadings = useCallback(() => getReadings(EXTRACTOR_ID, 288), []);

  const health = usePolling(fetchHealth, 2000);
  const alerts = usePolling(fetchAlerts, 2000);
  const readings = usePolling(fetchReadings, 3000);

  const error = health.error ?? alerts.error ?? readings.error;

  return (
    <main className="page">
      <header>
        <h1>Smart Dust Extractor</h1>
        <span className="muted">{EXTRACTOR_ID} · simulated data</span>
      </header>

      {error && <p className="error">Cannot reach the API at {API_URL}. Is the backend running? ({error})</p>}

      <div className="top">
        <HealthCard health={health.data} />
        <AlertList alerts={alerts.data} />
      </div>

      {readings.data && readings.data.length > 0 && (
        <div className="charts">
          <SensorChart title="Pressure drop" unit="Pa" readings={readings.data} field="diff_pressure" color="#4c8dff" limit={PRESSURE_LIMIT_PA} />
          <SensorChart title="Airflow" unit="m³/h" readings={readings.data} field="airflow" color="#30a46c" />
          <SensorChart title="Outlet PM2.5" unit="µg/m³" readings={readings.data} field="pm25_out" color="#f5a524" />
          <SensorChart title="Motor vibration" unit="mm/s" readings={readings.data} field="vibration" color="#e5484d" />
        </div>
      )}
    </main>
  );
}