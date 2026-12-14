import { useEffect, useMemo, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import {
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
} from 'recharts'
import { api } from '../api/client'
import ProgressBar from '../components/ProgressBar'
import StatusBadge from '../components/StatusBadge'

const STATUS_COLORS = {
  passed: '#2f9e6b',
  failed: '#dc5a5a',
  warning: '#d4a017',
  not_tested: '#93a1b3',
}

export default function JobDetail() {
  const { jobId } = useParams()
  const [job, setJob] = useState(null)
  const [selectedResultId, setSelectedResultId] = useState(null)
  const [detail, setDetail] = useState(null)
  const [error, setError] = useState('')

  useEffect(() => {
    let alive = true
    let timer

    async function poll() {
      try {
        const data = await api.getJob(jobId)
        if (!alive) return
        setJob(data)
        setError('')
        setSelectedResultId((current) => current || data.results?.[0]?.id || null)
        if (data.status === 'pending' || data.status === 'running') {
          timer = setTimeout(poll, 1500)
        }
      } catch (err) {
        if (alive) setError(err.message)
      }
    }

    poll()
    return () => {
      alive = false
      if (timer) clearTimeout(timer)
    }
  }, [jobId])

  useEffect(() => {
    if (!selectedResultId) return undefined
    let alive = true
    api
      .getResultDetail(jobId, selectedResultId)
      .then((data) => {
        if (alive) setDetail(data)
      })
      .catch((err) => {
        if (alive) setError(err.message)
      })
    return () => {
      alive = false
    }
  }, [jobId, selectedResultId, job?.completed_urls, job?.status])

  const chartData = useMemo(() => {
    if (!detail?.result) return []
    return [
      { name: 'passed', value: detail.result.passed_count || 0 },
      { name: 'failed', value: detail.result.failed_count || 0 },
      { name: 'warning', value: detail.result.warning_count || 0 },
      { name: 'not_tested', value: detail.result.not_tested_count || 0 },
    ].filter((d) => d.value > 0)
  }, [detail])

  if (!job && !error) {
    return <p className="muted">Loading job…</p>
  }

  return (
    <div className="stack">
      <div className="page-header">
        <div>
          <h2>Audit Job #{jobId}</h2>
          <p>
            Engine: {job?.engine} · Source: {job?.source} · Live progress updates while
            processing.
          </p>
        </div>
        <div className="actions">
          <Link className="btn btn-ghost" to="/history">
            Back to history
          </Link>
          {job && (job.status === 'completed' || job.status === 'failed') && (
            <a className="btn btn-primary" href={api.downloadReportUrl(job.id)}>
              Download Excel
            </a>
          )}
        </div>
      </div>

      {error && <div className="error-banner">{error}</div>}

      {job && (
        <>
          <div className="grid grid-4">
            <div className="card">
              <div className="stat-label">Status</div>
              <div style={{ marginTop: '0.6rem' }}>
                <StatusBadge status={job.status} />
              </div>
            </div>
            <div className="card">
              <div className="stat-label">Progress</div>
              <div className="stat-value">{job.progress_percent}%</div>
              <ProgressBar value={job.progress_percent} />
              <p className="muted">
                {job.completed_urls}/{job.total_urls} URLs
              </p>
            </div>
            <div className="card">
              <div className="stat-label">Overall Score</div>
              <div className="stat-value">
                {job.overall_score != null ? job.overall_score : '—'}
              </div>
            </div>
            <div className="card">
              <div className="stat-label">Engine Scores</div>
              <p>
                SEO <span className="score-pill">{job.seo_score ?? '—'}</span>
              </p>
              <p>
                AEO <span className="score-pill">{job.aeo_score ?? '—'}</span>
              </p>
              <p>
                GEO <span className="score-pill">{job.geo_score ?? '—'}</span>
              </p>
            </div>
          </div>

          <div className="grid grid-2">
            <div className="card table-wrap">
              <h3>URL Results</h3>
              <table>
                <thead>
                  <tr>
                    <th>URL</th>
                    <th>Status</th>
                    <th>Score</th>
                  </tr>
                </thead>
                <tbody>
                  {(job.results || []).map((result) => (
                    <tr
                      key={result.id}
                      style={{
                        cursor: 'pointer',
                        background:
                          selectedResultId === result.id ? 'rgba(31,143,110,0.08)' : undefined,
                      }}
                      onClick={() => setSelectedResultId(result.id)}
                    >
                      <td>{result.url}</td>
                      <td>
                        <StatusBadge status={result.status} />
                      </td>
                      <td>{result.overall_score ?? '—'}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <div className="card chart-box">
              <h3>Selected URL Status Mix</h3>
              {!chartData.length && <p className="muted">Waiting for check results…</p>}
              {!!chartData.length && (
                <ResponsiveContainer width="100%" height={240}>
                  <PieChart>
                    <Pie data={chartData} dataKey="value" nameKey="name" outerRadius={90}>
                      {chartData.map((entry) => (
                        <Cell key={entry.name} fill={STATUS_COLORS[entry.name] || '#93a1b3'} />
                      ))}
                    </Pie>
                    <Tooltip
                      contentStyle={{ background: '#171d25', border: '1px solid #2a3544' }}
                    />
                  </PieChart>
                </ResponsiveContainer>
              )}
            </div>
          </div>

          <div className="card table-wrap">
            <h3>Validation Checks</h3>
            {!detail?.checks?.length && (
              <p className="muted">Select a completed URL to view detailed checks.</p>
            )}
            {!!detail?.checks?.length && (
              <table>
                <thead>
                  <tr>
                    <th>Engine</th>
                    <th>Category</th>
                    <th>Check</th>
                    <th>Status</th>
                    <th>Message</th>
                    <th>Recommendation</th>
                  </tr>
                </thead>
                <tbody>
                  {detail.checks.map((check) => (
                    <tr key={`${check.engine}-${check.check_id}`}>
                      <td>{check.engine.toUpperCase()}</td>
                      <td>{check.category}</td>
                      <td>{check.name}</td>
                      <td>
                        <StatusBadge status={check.status} />
                      </td>
                      <td>
                        {check.message}
                        {check.evidence ? (
                          <div className="muted" style={{ marginTop: 4 }}>
                            Evidence: {check.evidence}
                          </div>
                        ) : null}
                      </td>
                      <td>{check.recommendation || '—'}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </div>

          {!!detail?.recommendations?.length && (
            <div className="card">
              <h3>Recommendations</h3>
              <ul>
                {detail.recommendations.map((rec) => (
                  <li key={rec}>{rec}</li>
                ))}
              </ul>
            </div>
          )}
        </>
      )}
    </div>
  )
}
