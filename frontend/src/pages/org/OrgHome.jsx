// Organization accounts: list my organizations and create a new one
import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { orgsApi } from '../../api/organizations'
import { useAuth } from '../../auth/AuthContext'
import { Empty, ErrorBox, Field, Loader } from '../../components/ui'

export default function OrgHome() {
  const { user } = useAuth()
  const qc = useQueryClient()
  const navigate = useNavigate()
  const [form, setForm] = useState({ name: '', description: '' })
  const orgs = useQuery({ queryKey: ['orgs'], queryFn: orgsApi.mine })
  const create = useMutation({
    mutationFn: () => orgsApi.create(form),
    onSuccess: (r) => { qc.invalidateQueries({ queryKey: ['orgs'] }); navigate(`/org/${r.data.id}`) },
  })
  return (
    <>
      <div className="page-head">
        <div><h1>Your organizations</h1><p className="muted">Hi {user.display_name}. Pick a workspace or start a new one.</p></div>
      </div>
      <div className="grid-2">
        <Loader query={orgs}>
          {(rows) => rows.length === 0 ? (
            <div className="card"><Empty title="No organizations yet">Create one, or open an invitation link from your team.</Empty></div>
          ) : (
            <div className="grid" style={{ alignContent: 'start' }}>
              {rows.map((o) => (
                <Link key={o.id} to={`/org/${o.id}`} className="card link">
                  <h3>{o.name}</h3>
                  <div className="card-meta"><span className="tag on">{o.my_role}</span><span>👥 {o.members} member{o.members === 1 ? '' : 's'}</span></div>
                  {o.description && <p className="small muted" style={{ margin: 0 }}>{o.description}</p>}
                </Link>
              ))}
            </div>
          )}
        </Loader>
        <form className="card" style={{ alignSelf: 'start' }} onSubmit={(e) => { e.preventDefault(); create.mutate() }}>
          <h2>New organization</h2>
          <ErrorBox error={create.error} />
          <Field label="Name"><input value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} required minLength={2} /></Field>
          <Field label="What do you do?" hint="optional"><textarea value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} /></Field>
          <button className="btn-primary" disabled={create.isPending}>Create</button>
        </form>
      </div>
    </>
  )
}
