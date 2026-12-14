import { NavLink, Outlet } from 'react-router-dom'

const links = [
  { to: '/', label: 'Overview', end: true },
  { to: '/seo', label: 'SEO Audit' },
  { to: '/aeo', label: 'AEO Audit' },
  { to: '/geo', label: 'GEO Audit' },
  { to: '/bulk', label: 'Bulk URL Analysis' },
  { to: '/history', label: 'Audit History' },
  { to: '/reports', label: 'Reports' },
]

export default function Layout() {
  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-kicker">Local Platform</div>
          <h1>Digital Visibility Analyzer</h1>
        </div>
        <nav className="nav">
          {links.map((link) => (
            <NavLink key={link.to} to={link.to} end={link.end}>
              {link.label}
            </NavLink>
          ))}
        </nav>
        <div className="sidebar-footer">
          SEO · AEO · GEO
          <br />
          Running locally on ports 3000 / 8000
        </div>
      </aside>
      <main className="main">
        <Outlet />
      </main>
    </div>
  )
}
