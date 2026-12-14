const API_BASE = ''

async function request(path, options = {}) {
  const response = await fetch(`${API_BASE}${path}`, options)
  if (!response.ok) {
    let detail = `Request failed (${response.status})`
    try {
      const data = await response.json()
      detail = data.detail || detail
    } catch {
      /* ignore */
    }
    throw new Error(typeof detail === 'string' ? detail : JSON.stringify(detail))
  }
  if (response.status === 204) return null
  const contentType = response.headers.get('content-type') || ''
  if (contentType.includes('application/json')) {
    return response.json()
  }
  return response
}

export const api = {
  health: () => request('/api/health'),
  stats: () => request('/api/dashboard/stats'),
  history: (limit = 50) => request(`/api/history?limit=${limit}`),
  createAudit: (url, engine) =>
    request('/api/audits', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ url, engine }),
    }),
  createBulkAudit: async (file, engine) => {
    const form = new FormData()
    form.append('engine', engine)
    form.append('file', file)
    return request('/api/audits/bulk', { method: 'POST', body: form })
  },
  getJob: (jobId) => request(`/api/audits/${jobId}`),
  getResultDetail: (jobId, resultId) =>
    request(`/api/audits/${jobId}/results/${resultId}`),
  downloadReportUrl: (jobId) => `/api/reports/${jobId}/download`,
}
