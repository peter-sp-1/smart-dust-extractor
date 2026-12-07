import type { Alert } from "../types";

export default function AlertList({ alerts }: { alerts: Alert[] | null }) {
  return (
    <section className="card">
      <h2>Alerts</h2>
      {alerts === null && <p className="muted">Loading…</p>}
      {alerts !== null && alerts.length === 0 && <p className="muted">No active alerts</p>}
      <ul className="alerts">
        {alerts?.map((a, i) => (
          // The index is OK as a key here: the list is replaced wholesale on every refresh.
          <li key={i} className={a.severity}>
            <strong>{a.severity.toUpperCase()}</strong> {a.message}
          </li>
        ))}
      </ul>
    </section>
  );
}