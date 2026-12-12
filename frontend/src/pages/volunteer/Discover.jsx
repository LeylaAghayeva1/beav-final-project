// Volunteer home: AI recommendations + all open opportunities (FR-04, FR-11)
import { useState } from 'react'
import { Link } from 'react-router-dom'
import { keepPreviousData, useQuery } from '@tanstack/react-query'
import { aiApi } from '../../api/ai'
import { formsApi } from '../../api/forms'
import { useAuth } from '../../auth/AuthContext'
import { FormCard, GroupCard } from '../../components/cards'
import { Empty, Loader, SectionTitle, Spinner } from '../../components/ui'

export default function Discover() {
  const { user } = useAuth()
  const [q, setQ] = useState('')
  const [tag, setTag] = useState('')
  const [page, setPage] = useState(1)
  const recs = useQuery({ queryKey: ['recommendations'], queryFn: aiApi.recommendations })
  const tags = useQuery({ queryKey: ['tags'], queryFn: formsApi.tags })
  const forms = useQuery({
    queryKey: ['forms', q, tag, page],
    queryFn: () => formsApi.browse({ q, tag, page, perPage: 9 }),
    placeholderData: keepPreviousData,
  })

  return (
    <>
      <div className="page-head">
        <div>
          <h1>Hi, {user.display_name.split(' ')[0]} 👋</h1>
          <p className="muted">Find something good to do this week.</p>
        </div>
      </div>

      <SectionTitle right={recs.data && <span className="small muted">{recs.data.meta.provider === 'ai' ? '✨ AI picks (NVIDIA Nemotron)' : 'Picked from your interests'}</span>}>
        Recommended for you
      </SectionTitle>
      {recs.isLoading ? <Spinner /> : !recs.data?.data.length ? (
        <div className="notice warn small">
          Add interests and skills to <Link to="/profile">your profile</Link> to get better recommendations.
        </div>
      ) : (
        <>
          {!user.interests.length && (
            <p className="small muted">Tip: add interests to <Link to="/profile">your profile</Link> for better picks.</p>
          )}
          <div className="grid">
            {recs.data.data.slice(0, 3).map((i) => i.type === 'form'
              ? <FormCard key={`f${i.id}`} f={i} reason={i.reason} />
              : <GroupCard key={`g${i.id}`} g={i} reason={i.reason} />)}
          </div>
        </>
      )}

      <SectionTitle>All opportunities</SectionTitle>
      <div className="row" style={{ marginBottom: 12 }}>
        <input className="search" placeholder="Search by title, place…" value={q} onChange={(e) => { setQ(e.target.value); setPage(1) }} />
      </div>
      <div style={{ marginBottom: 16 }}>
        {(tags.data || []).map((t) => (
          <button key={t} className={`tag ${tag === t ? 'on' : ''}`} onClick={() => { setTag(tag === t ? '' : t); setPage(1) }}>{t}</button>
        ))}
      </div>
      <Loader query={forms}>
        {(res) => res.data.length === 0 ? <Empty title="Nothing found">Try another word or tag.</Empty> : (
          <>
            <div className="grid">{res.data.map((f) => <FormCard key={f.id} f={f} />)}</div>
            {res.meta.pages > 1 && (
              <div className="row" style={{ justifyContent: 'center', marginTop: 20 }}>
                <button className="btn-sm" disabled={page <= 1} onClick={() => setPage(page - 1)}>← Previous</button>
                <span className="small muted">Page {page} of {res.meta.pages}</span>
                <button className="btn-sm" disabled={page >= res.meta.pages} onClick={() => setPage(page + 1)}>Next →</button>
              </div>
            )}
          </>
        )}
      </Loader>
    </>
  )
}
