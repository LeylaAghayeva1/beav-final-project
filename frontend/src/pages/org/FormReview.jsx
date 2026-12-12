// FR-05 + FR-12: one form for the organization: applications, answer charts, AI summary
import { useState } from 'react'
import { Link, useOutletContext, useParams } from 'react-router-dom'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { formsApi } from '../../api/forms'
import { submissionsApi } from '../../api/submissions'
import { BarList } from '../../components/charts'
import { Empty, ErrorBox, Loader, Status, formatDate, useNotify } from '../../components/ui'
import AiSummaryPanel from './AiSummaryPanel'
import ApplicationCard from './ApplicationCard'

export default function FormReview() {
  const { org } = useOutletContext()
  const { formId } = useParams()
  const qc = useQueryClient()
  const notify = useNotify()
  const [filter, setFilter] = useState('')
  const [view, setView] = useState('applications')
  const form = useQuery({ queryKey: ['form', formId], queryFn: () => formsApi.get(formId) })
  const subs = useQuery({ queryKey: ['subs', formId, filter], queryFn: () => submissionsApi.listForForm(formId, filter) })
  const stats = useQuery({ queryKey: ['form-stats', formId], queryFn: () => formsApi.stats(formId), enabled: view === 'answers' })
  const refresh = () => ['form', 'subs', 'form-stats', 'org-forms', 'analytics'].forEach((k) => qc.invalidateQueries({ queryKey: [k] }))
  const act = useMutation({ mutationFn: (action) => (action === 'publish' ? formsApi.publish(formId) : formsApi.close(formId)), onSuccess: (r) => { notify.ok(r); refresh() }, onError: notify.err })
  const canManage = org.permissions.includes('manage_forms')
  const canReview = org.permissions.includes('review')

  return (
    <Loader query={form}>
      {(f) => (
        <>
          <div className="row between" style={{ marginBottom: 18 }}>
            <div>
              <Link to={`/org/${org.id}/forms`} className="small">← Forms</Link>
              <h2 style={{ margin: '4px 0' }}>{f.title}</h2>
              <div className="card-meta" style={{ margin: 0 }}>
                <Status value={f.status} />
                {f.event_date && <span>📅 {formatDate(f.event_date)}</span>}
                {f.capacity && <span>👥 {f.taken}/{f.capacity} spots taken</span>}
              </div>
            </div>
            <div className="row">
              {f.status !== 'draft' && <Link to={`/forms/${f.id}`} className="btn btn-sm btn-ghost">Public page</Link>}
              {canManage && f.status !== 'closed' && <Link to={`/org/${org.id}/forms/${f.id}/edit`} className="btn btn-sm">Edit</Link>}
              {canManage && f.status !== 'published' && <button className="btn-sm btn-primary" onClick={() => act.mutate('publish')}>{f.status === 'closed' ? 'Reopen' : 'Publish'}</button>}
              {canManage && f.status === 'published' && <button className="btn-sm" onClick={() => confirm('Close registration?') && act.mutate('close')}>Close</button>}
            </div>
          </div>

          <div className="segmented" style={{ marginBottom: 16 }}>
            {[['applications', 'Applications'], ['answers', 'Answers at a glance'], ['ai', 'AI summary']].map(([v, l]) => (
              <button key={v} className={view === v ? 'on' : ''} onClick={() => setView(v)}>{l}</button>
            ))}
          </div>

          {view === 'applications' && (
            <>
              <div style={{ marginBottom: 12 }}>
                {[['', 'All'], ['pending', 'In review'], ['accepted', 'Accepted'], ['waitlisted', 'Waitlisted'], ['rejected', 'Declined'], ['withdrawn', 'Withdrawn']].map(([v, l]) => (
                  <button key={v} className={`tag ${filter === v ? 'on' : ''}`} onClick={() => setFilter(v)}>{l}</button>
                ))}
              </div>
              {!canReview ? <ErrorBox error={{ message: 'Your role cannot review applications.' }} /> : (
                <Loader query={subs}>
                  {(rows) => rows.length === 0 ? <div className="card"><Empty title="No applications here yet" /></div> : (
                    <div className="stack">{rows.map((s) => <ApplicationCard key={s.id} s={s} questions={f.questions} canReview={canReview} onSaved={refresh} />)}</div>
                  )}
                </Loader>
              )}
            </>
          )}

          {view === 'answers' && (
            <Loader query={stats}>
              {(st) => st.applications === 0 ? <div className="card"><Empty title="No answers yet" /></div> : (
                <div className="grid">
                  {st.questions.map((q) => (
                    <div className="card" key={q.id}>
                      <h3>{q.label}</h3>
                      <p className="small muted">{q.answered} answer{q.answered === 1 ? '' : 's'}</p>
                      {q.options ? <BarList items={q.options} /> : q.number ? (
                        <p>Average <b>{q.number.avg}</b> · min {q.number.min} · max {q.number.max}</p>
                      ) : <p className="small muted">Text answers: open the applications or the AI summary.</p>}
                    </div>
                  ))}
                </div>
              )}
            </Loader>
          )}

          {view === 'ai' && <AiSummaryPanel form={f} />}
        </>
      )}
    </Loader>
  )
}
