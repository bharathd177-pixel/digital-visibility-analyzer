export default function StatusBadge({ status }) {
  const value = (status || 'unknown').toLowerCase()
  return <span className={`badge badge-${value}`}>{value.replace('_', ' ')}</span>
}
