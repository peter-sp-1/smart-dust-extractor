import type { HealthResult } from "../api/client";

const STATUS_CLASS = {
  Good: "good",
  Fair: "fair",
  "Needs Maintenance": "bad",
} as const;

export default function HealthCard({ health }: { health: HealthResult | null }) {
  if (!health) return <section className="card">Loading…</section>;

  if (health.kind === "no-data") {
    return <section className="card">Waiting for the first readings…</section>;
  }

  if (health.kind === "warming") {
    const pct = Math.min(100, (health.readings / health.needed) * 100);
    return (
      <section className="card">
        <h2>Collecting data</h2>
        <p className="muted">
          A new filter needs about 48 h of readings before predictions start.
        </p>
        <div className="bar"><div className="bar-fill" style={{ width: `${pct}%` }} /></div>
        <p className="muted">{health.readings} / {health.needed} readings</p>
      </section>
    );
  }

  const { report } = health;
  const cls = STATUS_CLASS[report.status];
  return (
    <section className="card">
      <h2>Filter health</h2>
      <div className="score">{report.health_score.toFixed(0)}<span>/100</span></div>
      <div className="bar"><div className={`bar-fill ${cls}`} style={{ width: `${report.health_score}%` }} /></div>
      <p><span className={`badge ${cls}`}>{report.status}</span></p>
      <p>Predicted life left: <strong>{report.predicted_hours_remaining.toFixed(0)} h</strong></p>
      {report.is_anomalous && <p className="warn">Unusual sensor behaviour detected</p>}
    </section>
  );
}