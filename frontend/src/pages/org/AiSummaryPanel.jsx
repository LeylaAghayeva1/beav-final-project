// FR-12: AI summary of a form's answers + PDF export. Only counts and shared interests go to the AI (see docs/AI.md).
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { aiApi } from '../../api/ai'
import { BarList } from '../../components/charts'
import { Spinner, timeAgo, useNotify } from '../../components/ui'

export default function AiSummaryPanel({ form }) {
  const qc = useQueryClient()
  const notify = useNotify()
  const query = useQuery({ queryKey: ['summary', form.id], queryFn: () => aiApi.latestSummary(form.id) })
  const gen = useMutation({
    mutationFn: () => aiApi.createSummary(form.id),
    onSuccess: (r) => { notify.ok(r); qc.setQueryData(['summary', form.id], r.data) }, onError: notify.err,
  })
  const pdf = useMutation({
    mutationFn: () => aiApi.downloadSummaryPdf(form.id), onError: notify.err,
  })
  const s = query.data
  const list = (title, items) => items?.length > 0 && (<><h3 style={{ marginTop: 16 }}>{title}</h3><ul style={{ margin: 0, paddingLeft: 18 }}>{items.map((x, i) => <li key={i}>{x}</li>)}</ul></>)
  return (
    <div className="card">
      <div className="row between">
        <div>
          <h2 style={{ margin: 0 }}>AI summary</h2>
          <p className="small muted" style={{ margin: 0 }}>Common interests, skills and preferences across applicants. The AI gets counts and shared interests only, not applicants' names or contact details.</p>
        </div>
        <div className="row">
          <button className="btn-primary" disabled={gen.isPending} onClick={() => gen.mutate()}>{gen.isPending ? 'Thinking…' : s ? 'Refresh' : 'Generate'}</button>
          {s && <button disabled={pdf.isPending} onClick={() => pdf.mutate()}>⬇ Export PDF</button>}
        </div>
      </div>
      {query.isLoading || gen.isPending ? <Spinner /> : !s ? <p className="muted" style={{ marginTop: 14 }}>No summary yet.</p> : (
        <div style={{ marginTop: 14 }}>
          <p className="small muted">{s.provider === 'ai' ? `✨ Written by AI (${s.model || 'NVIDIA Nemotron'}), checked by beav` : 'Built-in analysis (AI was not available)'} · {timeAgo(s.created_at)}</p>
          <p style={{ fontSize: '1.05rem' }}>{s.overview}</p>
          {list('Preferences', s.preferences)}
          {list('What volunteers wrote', s.highlights)}
          {list('Suggestions', s.suggestions)}
          {(s.common_interests?.length > 0 || s.common_skills?.length > 0) && (
            <div className="grid" style={{ marginTop: 16 }}>
              {s.common_interests?.length > 0 && <div><h3>Common interests</h3><BarList items={s.common_interests} /></div>}
              {s.common_skills?.length > 0 && <div><h3>Common skills</h3><BarList items={s.common_skills} /></div>}
            </div>
          )}
        </div>
      )}
    </div>
  )
}
