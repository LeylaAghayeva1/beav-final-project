// FR-07: the organization creates, edits and deletes its community groups
import { useState } from 'react'
import { Link, useOutletContext } from 'react-router-dom'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { groupsApi } from '../../api/groups'
import { Empty, ErrorBox, Field, Loader, Tags, useNotify } from '../../components/ui'
import { can } from './permissions'

// Create / edit form for one group
function GroupForm({ org, initial, onDone }) {
  const notify = useNotify()
  const [g, setG] = useState(initial || { name: '', description: '', tags: [] })
  const [tags, setTags] = useState((initial?.tags || []).join(', '))
  const m = useMutation({
    mutationFn: () => {
      const body = { name: g.name, description: g.description, tags: tags.split(',').map((t) => t.trim()).filter(Boolean) }
      return initial ? groupsApi.update(initial.id, body) : groupsApi.create(org.id, body)
    },
    onSuccess: (r) => { notify.ok(r); onDone() },
  })
  return (
    <form className="card" onSubmit={(e) => { e.preventDefault(); m.mutate() }}>
      <h3>{initial ? 'Edit group' : 'New group'}</h3>
      <ErrorBox error={m.error} />
      <Field label="Name"><input value={g.name} onChange={(e) => setG({ ...g, name: e.target.value })} required minLength={2} /></Field>
      <Field label="Description"><textarea value={g.description} onChange={(e) => setG({ ...g, description: e.target.value })} /></Field>
      <Field label="Tags" hint="comma separated"><input value={tags} onChange={(e) => setTags(e.target.value)} placeholder="environment, outdoors" /></Field>
      <div className="row">
        <button className="btn-primary" disabled={m.isPending}>Save</button>
        <button type="button" className="btn-ghost" onClick={onDone}>Cancel</button>
      </div>
    </form>
  )
}

export default function OrgGroups() {
  const { org } = useOutletContext()
  const qc = useQueryClient()
  const notify = useNotify()
  const [editing, setEditing] = useState(null) // null | 'new' | group
  const query = useQuery({ queryKey: ['org-groups', org.id], queryFn: () => groupsApi.forOrg(org.id) })
  const refresh = () => { setEditing(null); qc.invalidateQueries({ queryKey: ['org-groups', org.id] }); qc.invalidateQueries({ queryKey: ['groups'] }) }
  const del = useMutation({ mutationFn: groupsApi.remove, onSuccess: (r) => { notify.ok(r); refresh() }, onError: notify.err })
  const manage = can(org, 'manage_groups')
  return (
    <>
      <div className="row between" style={{ marginBottom: 16 }}>
        <p className="muted" style={{ margin: 0 }}>Volunteers can discover, join and chat in your groups.</p>
        {manage && !editing && <button className="btn-primary" onClick={() => setEditing('new')}>+ New group</button>}
      </div>
      {editing && <div style={{ marginBottom: 16 }}><GroupForm org={org} initial={editing === 'new' ? null : editing} onDone={refresh} /></div>}
      <Loader query={query}>
        {(rows) => rows.length === 0 ? <div className="card"><Empty title="No groups yet" /></div> : (
          <div className="grid">
            {rows.map((g) => (
              <div className="card" key={g.id}>
                <h3><Link to={`/groups/${g.id}`}>{g.name}</Link></h3>
                <p className="small muted">👥 {g.members} members</p>
                {g.description && <p className="small">{g.description}</p>}
                <Tags tags={g.tags} />
                {manage && (
                  <div className="row" style={{ marginTop: 10 }}>
                    <button className="btn-sm" onClick={() => setEditing(g)}>Edit</button>
                    <button className="btn-sm btn-ghost btn-danger" onClick={() => confirm(`Delete "${g.name}" and its messages?`) && del.mutate(g.id)}>Delete</button>
                  </div>
                )}
              </div>
            ))}
          </div>
        )}
      </Loader>
    </>
  )
}
