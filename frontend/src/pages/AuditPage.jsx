import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { api } from '../api/client'

const copy = {
  seo: 'Rule-based Search Engine Optimization checks on title, meta, headings, links, and technical signals.',
  aeo: 'Answer Engine Optimization checks for FAQ/HowTo schema, Q&A patterns, and concise answer blocks.',
  geo: 'Generative Engine Optimization checks for entity markup, llms.txt, citations, and factual structure.',
}

export default function AuditPage({ engine, title }) {
  const navigate = useNavigate()
  const [url, setUrl] = useState('https://')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  async function onSubmit(event) {
    event.preventDefault()
    setError('')
    setLoading(true)
    try {
      const job = await api.createAudit(url.trim(), engine)
      navigate(`/jobs/${job.id}`)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="stack">
      <div className="page-header">
        <div>
          <h2>{title}</h2>
          <p>{copy[engine]}</p>
        </div>
      </div>

      {error && <div className="error-banner">{error}</div>}

      <div className="card">
        <form onSubmit={onSubmit}>
          <div className="form-row">
            <label>
              Webpage URL
              <input
                className="input"
                type="url"
                required
                value={url}
                onChange={(e) => setUrl(e.target.value)}
                placeholder="https://example.com/page"
              />
            </label>
          </div>
          <div className="actions">
            <button className="btn btn-primary" type="submit" disabled={loading}>
              {loading ? 'Starting…' : `Run ${engine.toUpperCase()} Audit`}
            </button>
          </div>
        </form>
      </div>
    </div>
  )
}
