// Page frame: top navigation (links depend on the account type) + the page below it
import { Link, NavLink, Outlet, useNavigate } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { notificationsApi } from '../api/notifications'
import { homeFor, useAuth } from '../auth/AuthContext'

export default function Layout() {
  const { user, signOut } = useAuth()
  const navigate = useNavigate()
  const ready = user && (user.is_verified || user.is_platform_admin)
  const unread = useQuery({
    queryKey: ['notifications', 'count'],
    queryFn: notificationsApi.unreadCount,
    enabled: !!ready,
    refetchInterval: 20_000,
  })

  const links = !ready ? [] : user.account_type === 'volunteer'
    ? [['/discover', 'Discover'], ['/groups', 'Groups'], ['/activity', 'My activity']]
    : [['/org', 'Organizations'], ['/groups', 'Groups']]
  if (user?.is_platform_admin) links.push(['/admin', 'Admin'])

  return (
    <>
      <header className="nav">
        <div className="nav-inner">
          <Link to={homeFor(user)} className="brand"><img src="/beav.png" alt="" />beav</Link>
          <nav className="nav-links">
            {links.map(([to, label]) => <NavLink key={to} to={to}>{label}</NavLink>)}
          </nav>
          <div className="nav-right">
            {ready && (
              <Link to="/notifications" className="bell" aria-label="Notifications">
                🔔{unread.data > 0 && <span className="dot">{unread.data}</span>}
              </Link>
            )}
            {user ? (
              <>
                {ready && <NavLink to="/profile" className="btn btn-ghost btn-sm">{user.display_name}</NavLink>}
                <button className="btn-sm" onClick={async () => { await signOut(); navigate('/') }}>Log out</button>
              </>
            ) : (
              <>
                <Link to="/login" className="btn btn-ghost btn-sm">Log in</Link>
                <Link to="/register" className="btn btn-primary btn-sm">Join beav</Link>
              </>
            )}
          </div>
        </div>
      </header>
      <main className="page"><Outlet /></main>
    </>
  )
}
