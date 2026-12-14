import { Navigate, Route, Routes } from 'react-router-dom'
import Layout from './components/Layout'
import Overview from './pages/Overview'
import AuditPage from './pages/AuditPage'
import BulkAnalysis from './pages/BulkAnalysis'
import History from './pages/History'
import Reports from './pages/Reports'
import JobDetail from './pages/JobDetail'

export default function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route path="/" element={<Overview />} />
        <Route path="/seo" element={<AuditPage engine="seo" title="SEO Audit" />} />
        <Route path="/aeo" element={<AuditPage engine="aeo" title="AEO Audit" />} />
        <Route path="/geo" element={<AuditPage engine="geo" title="GEO Audit" />} />
        <Route path="/bulk" element={<BulkAnalysis />} />
        <Route path="/history" element={<History />} />
        <Route path="/reports" element={<Reports />} />
        <Route path="/jobs/:jobId" element={<JobDetail />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Route>
    </Routes>
  )
}
