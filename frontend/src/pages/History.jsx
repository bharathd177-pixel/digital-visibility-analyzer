import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api/client'
import StatusBadge from '../components/StatusBadge'

export default function History() {
  const [jobs, setJobs] = useState([])
  const [total, setTotal] = useState(0)
  const [error, setError] = useState('')

  useEffect(() => {
    let alive = true
    api
      .history(100)
      .then((data) => {
        if (!alive) return
        setJobs(data.jobs || [])
        setTotal(data.total || 0)
      })
      .catch((err) => {
        if (alive) setError(err.message)
      })
    return () => {
      alive = false
    }
  }, [])

  return (
    <div className="stack">
      <div className="page-header">
        <div>
          <h2>Audit History</h2>
          <p>Local SQLite history of previous audit jobs ({total} total).</p>
        </div>
      </div>

      {error && <div className="error-banner">{error}</div>}

      <div className="card table-wrap">
        <table>
          <thead>
            <tr>
              <th>ID</th>
              <th>Engine</th>
              <th>Source</th>
              <th>URLs</th>
              <th>Status</th>
              <th>Overall</th>
              <th>Created</th>
              <th></th>
            </tr>
          </thead>
          <tbody>
            {!jobs.length && (
              <tr>
                <td colSpan={8} className="muted">
                  No history yet.
                </td>
              </tr>
            )}
            {jobs.map((job) => (
              <tr key={job.id}>
                <td>#{job.id}</td>
                <td>{job.engine}</td>
                <td>{job.source}</td>
                <td>
                  {job.completed_urls}/{job.total_urls}
                </td>
                <td>
                  <StatusBadge status={job.status} />
                </td>
                <td>
                  <span className="score-pill">
                    {job.overall_score != null ? job.overall_score : '—'}
                  </span>
                </td>
                <td>{job.created_at ? new Date(job.created_at).toLocaleString() : '—'}</td>
                <td>
                  <Link to={`/jobs/${job.id}`}>View</Link>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}
