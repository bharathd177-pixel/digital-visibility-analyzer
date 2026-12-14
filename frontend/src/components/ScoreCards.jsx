export default function ScoreCards({ stats }) {
  const items = [
    { label: 'Total Jobs', value: stats?.total_jobs ?? 0 },
    { label: 'Completed Jobs', value: stats?.completed_jobs ?? 0 },
    { label: 'URLs Audited', value: stats?.total_urls_audited ?? 0 },
    {
      label: 'Avg Overall Score',
      value: stats?.average_overall_score != null ? stats.average_overall_score : '—',
    },
  ]

  return (
    <div className="grid grid-4">
      {items.map((item) => (
        <div className="card" key={item.label}>
          <div className="stat-label">{item.label}</div>
          <div className="stat-value">{item.value}</div>
        </div>
      ))}
    </div>
  )
}
