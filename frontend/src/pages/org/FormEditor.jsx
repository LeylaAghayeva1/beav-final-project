// FR-03: create or edit a registration form and its questions
import { useState } from 'react'
import { Link, useNavigate, useOutletContext, useParams } from 'react-router-dom'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { formsApi } from '../../api/forms'
import { ErrorBox, Field, Loader, useNotify } from '../../components/ui'

const TYPES = [
  ['short_text', 'Short answer'], ['long_text', 'Paragraph'], ['single_choice', 'One choice'],
  ['multi_choice', 'Several choices'], ['yes_no', 'Yes / No'], ['number', 'Number'],
]
const isChoice = (t) => t === 'single_choice' || t === 'multi_choice'

function Editor({ org, initial }) {
  const navigate = useNavigate()
  const qc = useQueryClient()
  const notify = useNotify()
  const [f, setF] = useState(() => ({
    title: initial?.title || '', description: initial?.description || '', location: initial?.location || '',
    event_date: initial?.event_date || '', capacity: initial?.capacity ?? '', tags: (initial?.tags || []).join(', '),
  }))
  const [qs, setQs] = useState(() => (initial?.questions || [{ id: 'q1', label: '', type: 'short_text', required: true, options: [] }])
    .map((q) => ({ ...q, optionsText: (q.options || []).join('\n') })))
  const setQ = (i, patch) => setQs(qs.map((q, j) => (j === i ? { ...q, ...patch } : q)))
  const move = (i, d) => { const c = [...qs]; [c[i], c[i + d]] = [c[i + d], c[i]]; setQs(c) }
  const addQ = () => {
    const n = Math.max(0, ...qs.map((q) => Number(q.id.replace(/\D/g, '')) || 0)) + 1
    setQs([...qs, { id: `q${n}`, label: '', type: 'short_text', required: false, optionsText: '' }])
  }
  const save = useMutation({
    mutationFn: () => {
      const body = {
        title: f.title, description: f.description, location: f.location,
        event_date: f.event_date || null, capacity: f.capacity === '' ? null : Number(f.capacity),
        tags: f.tags.split(',').map((t) => t.trim()).filter(Boolean),
        questions: qs.map(({ id, label, type, required, optionsText }) => ({
          id, label, type, required, options: isChoice(type) ? optionsText.split('\n').map((o) => o.trim()).filter(Boolean) : [],
        })),
      }
      return initial ? formsApi.update(initial.id, body) : formsApi.create(org.id, body)
    },
    onSuccess: (r) => {
      notify.ok(r)
      qc.invalidateQueries({ queryKey: ['org-forms', org.id] })
      qc.invalidateQueries({ queryKey: ['form', String(r.data.id)] })
      navigate(`/org/${org.id}/forms/${r.data.id}`)
    },
  })
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value })

  return (
    <form onSubmit={(e) => { e.preventDefault(); save.mutate() }}>
      <div className="row between" style={{ marginBottom: 14 }}>
        <h2 style={{ margin: 0 }}>{initial ? `Edit “${initial.title}”` : 'New registration form'}</h2>
        {initial?.status === 'published' && <span className="small muted">Applicants will be notified about changes.</span>}
      </div>
      <ErrorBox error={save.error} />
      <div className="grid-2">
        <div className="card">
          <Field label="Title"><input value={f.title} onChange={set('title')} required minLength={3} placeholder="e.g. Caspian Beach Cleanup" /></Field>
          <Field label="Description"><textarea value={f.description} onChange={set('description')} placeholder="What will volunteers do? What should they bring?" /></Field>
          <div className="row" style={{ alignItems: 'flex-start' }}>
            <div style={{ flex: 2, minWidth: 180 }}><Field label="Location"><input value={f.location} onChange={set('location')} /></Field></div>
            <div style={{ flex: 1, minWidth: 140 }}><Field label="Date"><input type="date" value={f.event_date} onChange={set('event_date')} /></Field></div>
            <div style={{ flex: 1, minWidth: 110 }}><Field label="Spots" hint="optional"><input type="number" min="1" value={f.capacity} onChange={set('capacity')} /></Field></div>
          </div>
          <Field label="Tags" hint="comma separated, helps recommendations"><input value={f.tags} onChange={set('tags')} placeholder="environment, outdoors" /></Field>
        </div>
        <div className="card flat" style={{ alignSelf: 'start' }}>
          <h3>Tips</h3>
          <p className="small muted" style={{ margin: 0 }}>Ask only what you really need: less personal data is safer for everyone.
            Choice questions give you charts and a better AI summary. Forms are saved as drafts until you publish them.</p>
        </div>
      </div>

      <h2 style={{ marginTop: 24 }}>Questions</h2>
      {qs.map((q, i) => (
        <div className="q-card" key={q.id}>
          <div className="q-grid">
            <Field label={`Question ${i + 1}`}><input value={q.label} onChange={(e) => setQ(i, { label: e.target.value })} required placeholder="Your question" /></Field>
            <Field label="Type">
              <select value={q.type} onChange={(e) => setQ(i, { type: e.target.value })}>
                {TYPES.map(([v, l]) => <option key={v} value={v}>{l}</option>)}
              </select>
            </Field>
          </div>
          {isChoice(q.type) && (
            <Field label="Options" hint="one per line, at least 2">
              <textarea value={q.optionsText} onChange={(e) => setQ(i, { optionsText: e.target.value })} style={{ minHeight: 70 }} placeholder={'Morning\nAfternoon'} />
            </Field>
          )}
          <div className="row">
            <label className="row" style={{ margin: 0, fontWeight: 600 }}>
              <input type="checkbox" checked={q.required} onChange={(e) => setQ(i, { required: e.target.checked })} /> Required
            </label>
            <div className="spacer" />
            <button type="button" className="btn-sm btn-ghost" disabled={i === 0} onClick={() => move(i, -1)} aria-label="Move up">↑</button>
            <button type="button" className="btn-sm btn-ghost" disabled={i === qs.length - 1} onClick={() => move(i, 1)} aria-label="Move down">↓</button>
            <button type="button" className="btn-sm btn-ghost btn-danger" onClick={() => setQs(qs.filter((_, j) => j !== i))}>Remove</button>
          </div>
        </div>
      ))}
      <div className="row" style={{ marginTop: 10 }}>
        <button type="button" onClick={addQ}>+ Add question</button>
        <div className="spacer" />
        <Link to={`/org/${org.id}/forms`} className="btn btn-ghost">Cancel</Link>
        <button className="btn-primary" disabled={save.isPending}>{save.isPending ? 'Saving…' : 'Save form'}</button>
      </div>
    </form>
  )
}

export default function FormEditor() {
  const { org } = useOutletContext()
  const { formId } = useParams()
  const query = useQuery({ queryKey: ['form', formId], queryFn: () => formsApi.get(formId), enabled: !!formId })
  if (!formId) return <Editor org={org} />
  return <Loader query={query}>{(f) => <Editor org={org} initial={f} />}</Loader>
}
