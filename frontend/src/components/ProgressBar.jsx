export default function ProgressBar({ value }) {
  const pct = Math.max(0, Math.min(100, Number(value) || 0))
  return (
    <div className="progress" aria-label={`Progress ${pct}%`}>
      <span style={{ width: `${pct}%` }} />
    </div>
  )
}
