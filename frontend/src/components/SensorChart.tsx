import {
  CartesianGrid, Line, LineChart, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis,
} from "recharts";
import type { SensorReading } from "../types";

interface Props {
  title: string;
  unit: string;
  readings: SensorReading[];
  field: "diff_pressure" | "airflow" | "pm25_out" | "vibration" | "temperature";
  color: string;
  limit?: number; // optional red reference line (e.g. the filter replacement pressure)
}

const formatTime = (iso: string) =>
  new Date(iso).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });

export default function SensorChart({ title, unit, readings, field, color, limit }: Props) {
  const data = readings.map((r) => ({ time: formatTime(r.timestamp), value: r[field] }));
  return (
    <section className="card">
      <h2>{title} <span className="muted">({unit})</span></h2>
      <ResponsiveContainer width="100%" height={180}>
        <LineChart data={data}>
          <CartesianGrid strokeDasharray="3 3" stroke="#2a2f3a" />
          <XAxis dataKey="time" tick={{ fontSize: 11 }} minTickGap={50} />
          <YAxis tick={{ fontSize: 11 }} domain={["auto", "auto"]} width={50} />
          <Tooltip />
          <Line type="monotone" dataKey="value" stroke={color} dot={false} strokeWidth={1.5} isAnimationActive={false} />
          {limit !== undefined && <ReferenceLine y={limit} stroke="#e5484d" strokeDasharray="4 4" />}
        </LineChart>
      </ResponsiveContainer>
    </section>
  );
}