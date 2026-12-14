import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api/client'
import StatusBadge from '../components/StatusBadge'

export default function Reports() {
  const [jobs, setJobs] = useState([])
  const [error, setError] = useState('')

  useEffect(() => {
    let alive = true
    api
      .history(100)
      .then((data) => {
        if (!alive) return
        setJobs((data.jobs || []).filter((j) => j.status === 'completed' || j.report_path))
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
          <h2>Reports</h2>
          <p>
            Download consolidated Excel reports stored in the local{' '}
            <code>backend/reports</code> folder.
          </p>
        </div>
      </div>

      {error && <div className="error-banner">{error}</div>}

      <div className="card table-wrap">
        <table>
          <thead>
            <tr>
              <th>Job</th>
              <th>Engine</th>
              <th>Status</th>
              <th>Score</th>
              <th>Report</th>
            </tr>
          </thead>
          <tbody>
            {!jobs.length && (
              <tr>
                <td colSpan={5} className="muted">
                  No reports available yet. Complete an audit first.
                </td>
              </tr>
            )}
            {jobs.map((job) => (
              <tr key={job.id}>
                <td>
                  <Link to={`/jobs/${job.id}`}>#{job.id}</Link>
                </td>
                <td>{job.engine}</td>
                <td>
                  <StatusBadge status={job.status} />
                </td>
                <td>{job.overall_score != null ? job.overall_score : '—'}</td>
                <td>
                  <a className="btn btn-secondary" href={api.downloadReportUrl(job.id)}>
                    Download Excel
                  </a>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}
