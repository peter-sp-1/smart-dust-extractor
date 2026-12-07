// These mirror backend/app/schemas.py. If the backend schema changes, change these too.
// (Later improvement: generate them automatically from the API's OpenAPI spec.)

export interface SensorReading {
  extractor_id: string;
  timestamp: string; // ISO date string
  pm25_out: number;
  pm10_out: number;
  diff_pressure: number;
  airflow: number;
  vibration: number;
  temperature: number;
}

export type HealthStatus = "Good" | "Fair" | "Needs Maintenance";

export interface HealthReport {
  extractor_id: string;
  timestamp: string;
  health_score: number;
  status: HealthStatus;
  predicted_hours_remaining: number;
  is_anomalous: boolean;
}

export interface Alert {
  extractor_id: string;
  timestamp: string;
  severity: "warning" | "critical";
  message: string;
}