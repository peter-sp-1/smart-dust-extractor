import type { Alert, HealthReport, SensorReading } from "../types";

export const API_URL: string = import.meta.env.VITE_API_URL ?? "http://127.0.0.1:8000";

// The health endpoint has THREE normal outcomes, not two. Modelling them as a union type
// forces the UI to handle each one (TypeScript errors if a case is forgotten).
export type HealthResult =
  | { kind: "ready"; report: HealthReport }
  | { kind: "warming"; readings: number; needed: number } // HTTP 409: still collecting data
  | { kind: "no-data" }; // HTTP 404: this extractor has sent nothing yet

async function getJson<T>(path: string): Promise<T> {
  const res = await fetch(`${API_URL}${path}`);
  if (!res.ok) throw new Error(`${path} failed with status ${res.status}`);
  return res.json() as Promise<T>;
}

export async function getHealth(extractorId: string): Promise<HealthResult> {
  const res = await fetch(`${API_URL}/extractors/${extractorId}/health`);
  if (res.status === 404) return { kind: "no-data" };
  if (res.status === 409) {
    const body = await res.json();
    return { kind: "warming", readings: body.detail.readings, needed: body.detail.needed };
  }
  if (!res.ok) throw new Error(`Health request failed with status ${res.status}`);
  return { kind: "ready", report: (await res.json()) as HealthReport };
}

export const getReadings = (extractorId: string, limit = 288) =>
  getJson<SensorReading[]>(`/readings/${extractorId}?limit=${limit}`);

export async function getAlerts(extractorId: string): Promise<Alert[]> {
  const res = await fetch(`${API_URL}/extractors/${extractorId}/alerts`);
  if (res.status === 404) return []; // nothing sent yet, so nothing to alert about
  if (!res.ok) throw new Error(`Alerts request failed with status ${res.status}`);
  return (await res.json()) as Alert[];
}