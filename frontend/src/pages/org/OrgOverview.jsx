// FR-06: the analytics dashboard of an organization (numbers only, no personal data)
import { Link, useOutletContext } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { orgsApi } from '../../api/organizations'
import { BarList, Columns } from '../../components/charts'
import { Loader, SectionTitle, Stat, Status } from '../../components/ui'

export default function OrgOverview() {
  const { org } = useOutletContext()
  const query = useQuery({ queryKey: ['analytics', org.id], queryFn: () => orgsApi.analytics(org.id) })
  const label = { pending: 'In review', accepted: 'Accepted', waitlisted: 'Waitlisted', rejected: 'Not accepted', withdrawn: 'Withdrawn' }
  return (
    <Loader query={query}>
      {(a) => (
        <>
          <div className="stats">
            <Stat n={a.totals.applications} label="Applications" />
            <Stat n={a.totals.unique_volunteers} label="Volunteers" />
            <Stat n={a.totals.acceptance_rate != null ? `${a.totals.acceptance_rate}%` : '–'} label="Acceptance rate" />
            <Stat n={`${a.totals.published_forms}/${a.totals.forms}`} label="Open forms" />
            <Stat n={a.totals.group_members} label="Group members" />
          </div>

          <div className="grid-2" style={{ marginTop: 16 }}>
            <div className="card">
              <h3>Applications, last 30 days</h3>
              <p className="small muted">Hover a column to see the day.</p>
              <Columns points={a.applications_per_day} />
            </div>
            <div className="card">
              <h3>By status</h3>
              <BarList items={Object.entries(a.applications_by_status).map(([k, v]) => ({ label: label[k] || k, count: v }))} />
            </div>
          </div>

          <SectionTitle>Forms</SectionTitle>
          {a.per_form.length === 0 ? <p className="muted">No forms yet.</p> : (
            <div className="card flat table-wrap">
              <table>
                <thead><tr><th>Form</th><th>Status</th><th>Applications</th><th>Accepted</th><th>Filled</th></tr></thead>
                <tbody>{a.per_form.map((f) => (
                  <tr key={f.id}>
                    <td><Link to={`/org/${org.id}/forms/${f.id}`}>{f.title}</Link></td>
                    <td><Status value={f.status} /></td>
                    <td>{f.applications}</td>
                    <td>{f.accepted}{f.capacity ? ` / ${f.capacity}` : ''}</td>
                    <td>{f.fill_rate != null ? `${f.fill_rate}%` : '–'}</td>
                  </tr>
                ))}</tbody>
              </table>
            </div>
          )}

          <div className="grid" style={{ marginTop: 16 }}>
            <div className="card"><h3>Common interests</h3><p className="small muted">Shown when 2+ applicants share it.</p><BarList items={a.top_interests} empty="Not enough data yet." /></div>
            <div className="card"><h3>Common skills</h3><p className="small muted">Shown when 2+ applicants share it.</p><BarList items={a.top_skills} empty="Not enough data yet." /></div>
            <div className="card"><h3>Group members</h3><BarList items={a.groups.map((g) => ({ label: g.name, count: g.members }))} empty="No groups yet." /></div>
          </div>
        </>
      )}
    </Loader>
  )
}
