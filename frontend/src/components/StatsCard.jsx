export default function StatsCard({ label, value, color, icon }) {
  return (
    <div className="stat-card">
      <div className="stat-value" style={color ? { color } : {}}>
        {icon && <span style={{ marginRight: 4 }}>{icon}</span>}
        {value}
      </div>
      <div className="stat-label">{label}</div>
    </div>
  )
}
