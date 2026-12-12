// FR-05: one application, opened to read the answers and accept / waitlist / decline it
import { useState } from 'react'
import { useMutation } from '@tanstack/react-query'
import { submissionsApi } from '../../api/submissions'
import { answerText } from '../../components/QuestionField'
import { Field, Status, Tags, timeAgo, useNotify } from '../../components/ui'

export default function ApplicationCard({ s, questions, canReview, onSaved }) {
  const [open, setOpen] = useState(false)
  const [status, setStatus] = useState(s.status)
  const [note, setNote] = useState(s.note)
  const notify = useNotify()
  const save = useMutation({
    mutationFn: () => submissionsApi.review(s.id, status, note),
    onSuccess: (r) => { notify.ok(r); onSaved() }, onError: notify.err,
  })
  const a = s.applicant
  return (
    <div className="card flat" style={{ padding: 0 }}>
      <button onClick={() => setOpen(!open)} style={{ width: '100%', border: 0, borderRadius: 'var(--radius)', background: 'transparent', padding: '14px 18px', fontWeight: 400 }}>
        <div className="row" style={{ width: '100%' }}>
          <b>{a.display_name}</b>
          <span className="small muted">{a.city}</span>
          <div className="spacer" />
          <span className="small muted">{timeAgo(s.created_at)}</span>
          <Status value={s.status} />
          <span className="muted">{open ? '▴' : '▾'}</span>
        </div>
      </button>
      {open && (
        <div style={{ padding: '0 18px 18px' }} className="grid-2">
          <div>
            {questions.map((q) => (
              <div key={q.id} style={{ marginBottom: 10 }}>
                <div className="small muted">{q.label}</div>
                <div style={{ whiteSpace: 'pre-line' }}>{answerText(q, s.answers[q.id])}</div>
              </div>
            ))}
          </div>
          <div className="stack">
            <div className="small">
              {a.bio && <p>{a.bio}</p>}
              {a.interests.length > 0 && <><span className="muted">Interests</span><Tags tags={a.interests} /></>}
              {a.skills.length > 0 && <><span className="muted">Skills</span><Tags tags={a.skills} /></>}
            </div>
            {canReview && s.status !== 'withdrawn' && (
              <div>
                <Field label="Decision">
                  <select value={status} onChange={(e) => setStatus(e.target.value)}>
                    <option value="pending">In review</option><option value="accepted">Accept</option>
                    <option value="waitlisted">Waitlist</option><option value="rejected">Decline</option>
                  </select>
                </Field>
                <Field label="Note to volunteer" hint="optional"><textarea value={note} onChange={(e) => setNote(e.target.value)} style={{ minHeight: 60 }} /></Field>
                <button className="btn-primary btn-sm" disabled={save.isPending || (status === s.status && note === s.note)} onClick={() => save.mutate()}>Save & notify</button>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  )
}
