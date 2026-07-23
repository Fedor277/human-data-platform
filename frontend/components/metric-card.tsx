export function MetricCard({ label, value, delta }: { label: string; value: string | number; delta: string }) {
  return <div className="card metric"><div className="metric-label">{label}</div><div className="metric-value">{value}</div><div className="metric-delta">{delta}</div></div>;
}
