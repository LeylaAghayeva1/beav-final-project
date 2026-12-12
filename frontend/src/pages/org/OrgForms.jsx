// FR-03: the organization's forms with publish / close / delete buttons
import { Link, useOutletContext } from 'react-router-dom'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { formsApi } from '../../api/forms'
import { Empty, Loader, Status, Tags, formatDate, useNotify } from '../../components/ui'
import { can } from './permissions'

const formActions = { publish: formsApi.publish, close: formsApi.close, delete: formsApi.remove }

export default function OrgForms() {
  const { org } = useOutletContext()
  const qc = useQueryClient()
  const notify = useNotify()
  const query = useQuery({ queryKey: ['org-forms', org.id], queryFn: () => formsApi.listForOrg(org.id) })
  const act = useMutation({
    mutationFn: ({ id, action }) => formActions[action](id),
    onSuccess: (r) => { notify.ok(r); qc.invalidateQueries({ queryKey: ['org-forms', org.id] }); qc.invalidateQueries({ queryKey: ['analytics', org.id] }) },
    onError: notify.err,
  })
  const manage = can(org, 'manage_forms')
  return (
    <>
      <div className="row between" style={{ marginBottom: 16 }}>
        <p className="muted" style={{ margin: 0 }}>Draft → publish → close. Applicants get notified when a form changes.</p>
        {manage && <Link to={`/org/${org.id}/forms/new`} className="btn btn-primary">+ New form</Link>}
      </div>
      <Loader query={query}>
        {(rows) => rows.length === 0 ? <div className="card"><Empty title="No forms yet">Create your first registration form.</Empty></div> : (
          <div className="card flat table-wrap">
            <table>
              <thead><tr><th>Form</th><th>Status</th><th>Date</th><th>Applications</th><th></th></tr></thead>
              <tbody>{rows.map((f) => (
                <tr key={f.id}>
                  <td><Link to={`/org/${org.id}/forms/${f.id}`}><b>{f.title}</b></Link><br /><Tags tags={f.tags} /></td>
                  <td><Status value={f.status} /></td>
                  <td className="small">{formatDate(f.event_date) || '–'}</td>
                  <td>{f.submissions}{f.capacity ? <span className="muted small"> · {f.taken}/{f.capacity} spots</span> : ''}</td>
                  <td>
                    <div className="row" style={{ justifyContent: 'flex-end' }}>
                      {manage && f.status !== 'closed' && <Link to={`/org/${org.id}/forms/${f.id}/edit`} className="btn btn-sm btn-ghost">Edit</Link>}
                      {manage && f.status !== 'published' && <button className="btn-sm" onClick={() => act.mutate({ id: f.id, action: 'publish' })}>{f.status === 'closed' ? 'Reopen' : 'Publish'}</button>}
                      {manage && f.status === 'published' && <button className="btn-sm" onClick={() => confirm('Close registration?') && act.mutate({ id: f.id, action: 'close' })}>Close</button>}
                      {manage && f.status === 'draft' && f.submissions === 0 && <button className="btn-sm btn-ghost btn-danger" onClick={() => confirm('Delete this draft?') && act.mutate({ id: f.id, action: 'delete' })}>Delete</button>}
                    </div>
                  </td>
                </tr>
              ))}</tbody>
            </table>
          </div>
        )}
      </Loader>
    </>
  )
}
