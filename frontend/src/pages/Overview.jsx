import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { api } from '../api/client'
import ScoreCards from '../components/ScoreCards'
import StatusBadge from '../components/StatusBadge'

export default function Overview() {
  const [stats, setStats] = useState(null)
  const [error, setError] = useState('')

  useEffect(() => {
    let alive = true
    api
      .stats()
      .then((data) => {
        if (alive) setStats(data)
      })
      .catch((err) => {
        if (alive) setError(err.message)
      })
    return () => {
      alive = false
    }
  }, [])

  const chartData = [
    { name: 'SEO', score: stats?.average_seo_score ?? 0 },
    { name: 'AEO', score: stats?.average_aeo_score ?? 0 },
    { name: 'GEO', score: stats?.average_geo_score ?? 0 },
  ]

  return (
    <div className="stack">
      <div className="page-header">
        <div>
          <h2>Overview</h2>
          <p>
            Enterprise dashboard for local SEO, AEO, and GEO audits. Run single or bulk
            URL analysis and track scores over time.
          </p>
        </div>
        <div className="actions">
          <Link className="btn btn-primary" to="/seo">
            New SEO Audit
          </Link>
          <Link className="btn btn-secondary" to="/bulk">
            Bulk Analysis
          </Link>
        </div>
      </div>

      {error && <div className="error-banner">{error}</div>}

      <ScoreCards stats={stats} />

      <div className="grid grid-2">
        <div className="card chart-box">
          <h3>Average Engine Scores</h3>
          <ResponsiveContainer width="100%" height={240}>
            <BarChart data={chartData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#2a3544" />
              <XAxis dataKey="name" stroke="#93a1b3" />
              <YAxis domain={[0, 100]} stroke="#93a1b3" />
              <Tooltip
                contentStyle={{ background: '#171d25', border: '1px solid #2a3544' }}
              />
              <Bar dataKey="score" fill="#1f8f6e" radius={[6, 6, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>

        <div className="card">
          <h3>Recent Jobs</h3>
          {!stats?.recent_jobs?.length && <p className="muted">No audits yet.</p>}
          {!!stats?.recent_jobs?.length && (
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>ID</th>
                    <th>Engine</th>
                    <th>Status</th>
                    <th>Score</th>
                    <th></th>
                  </tr>
                </thead>
                <tbody>
                  {stats.recent_jobs.map((job) => (
                    <tr key={job.id}>
                      <td>#{job.id}</td>
                      <td>{job.engine}</td>
                      <td>
                        <StatusBadge status={job.status} />
                      </td>
                      <td>
                        <span className="score-pill">
                          {job.overall_score != null ? job.overall_score : '—'}
                        </span>
                      </td>
                      <td>
                        <Link to={`/jobs/${job.id}`}>Open</Link>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
