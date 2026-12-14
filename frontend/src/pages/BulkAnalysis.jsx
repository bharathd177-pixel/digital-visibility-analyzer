import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { api } from '../api/client'

export default function BulkAnalysis() {
  const navigate = useNavigate()
  const [engine, setEngine] = useState('complete')
  const [file, setFile] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  async function onSubmit(event) {
    event.preventDefault()
    setError('')
    if (!file) {
      setError('Choose an Excel file with URLs in the first column.')
      return
    }
    setLoading(true)
    try {
      const job = await api.createBulkAudit(file, engine)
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
          <h2>Bulk URL Analysis</h2>
          <p>
            Upload an Excel workbook (.xlsx) with one URL per row in the first column.
            Select SEO, AEO, GEO, or complete analysis.
          </p>
        </div>
      </div>

      {error && <div className="error-banner">{error}</div>}

      <div className="card">
        <form onSubmit={onSubmit}>
          <div className="form-row">
            <label>
              Analysis type
              <select
                className="select"
                value={engine}
                onChange={(e) => setEngine(e.target.value)}
              >
                <option value="complete">Complete (SEO + AEO + GEO)</option>
                <option value="seo">SEO only</option>
                <option value="aeo">AEO only</option>
                <option value="geo">GEO only</option>
              </select>
            </label>
            <label>
              Excel file
              <input
                className="file"
                type="file"
                accept=".xlsx,.xlsm,.xltx,.xltm"
                onChange={(e) => setFile(e.target.files?.[0] || null)}
              />
            </label>
          </div>
          <div className="actions">
            <button className="btn btn-primary" type="submit" disabled={loading}>
              {loading ? 'Uploading…' : 'Start Bulk Audit'}
            </button>
          </div>
        </form>
      </div>
    </div>
  )
}
