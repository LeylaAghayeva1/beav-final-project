// Frame of one organization's workspace: title + tabs. The tab pages get `org` through the outlet context.
import { Link, NavLink, Outlet, useParams } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { orgsApi } from '../../api/organizations'
import { Loader } from '../../components/ui'

export default function OrgShell() {
  const { orgId } = useParams()
  const query = useQuery({ queryKey: ['org', orgId], queryFn: () => orgsApi.get(orgId) })
  return (
    <Loader query={query}>
      {(org) => (
        <>
          <div className="page-head">
            <div>
              <Link to="/org" className="small">← All organizations</Link>
              <h1 style={{ marginTop: 4 }}>{org.name}</h1>
              <p className="muted small">You are <b>{org.my_role}</b> · {org.members} member{org.members === 1 ? '' : 's'}</p>
            </div>
          </div>
          <nav className="tabs">
            <NavLink end to={`/org/${org.id}`}>Overview</NavLink>
            <NavLink to={`/org/${org.id}/forms`}>Forms</NavLink>
            <NavLink to={`/org/${org.id}/groups`}>Groups</NavLink>
            <NavLink to={`/org/${org.id}/members`}>Members</NavLink>
          </nav>
          <Outlet context={{ org }} />
        </>
      )}
    </Loader>
  )
}
