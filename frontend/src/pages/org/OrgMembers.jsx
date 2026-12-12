// FR-15: members, roles, invitation links and organization settings
import { useState } from 'react'
import { useNavigate, useOutletContext } from 'react-router-dom'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { orgsApi } from '../../api/organizations'
import { useAuth } from '../../auth/AuthContext'
import { Field, Loader, formatDate, useNotify, useToast } from '../../components/ui'
import { can } from './permissions'

export default function OrgMembers() {
  const { org } = useOutletContext()
  const { user } = useAuth()
  const qc = useQueryClient()
  const notify = useNotify()
  const toast = useToast()
  const navigate = useNavigate()
  const [role, setRole] = useState('manager')
  const [settings, setSettings] = useState({ name: org.name, description: org.description })
  const owner = can(org, 'invite')
  const members = useQuery({ queryKey: ['members', org.id], queryFn: () => orgsApi.members(org.id) })
  const invites = useQuery({ queryKey: ['invites', org.id], queryFn: () => orgsApi.invitations(org.id), enabled: owner })
  const refresh = () => { qc.invalidateQueries({ queryKey: ['members', org.id] }); qc.invalidateQueries({ queryKey: ['invites', org.id] }); qc.invalidateQueries({ queryKey: ['org', String(org.id)] }) }
  const opts = { onSuccess: (r) => { notify.ok(r); refresh() }, onError: notify.err }
  const invite = useMutation({ mutationFn: () => orgsApi.invite(org.id, role), ...opts })
  const revoke = useMutation({ mutationFn: (id) => orgsApi.revokeInvitation(org.id, id), ...opts })
  const changeRole = useMutation({ mutationFn: ({ id, role }) => orgsApi.changeRole(org.id, id, role), ...opts })
  const removeM = useMutation({
    mutationFn: (m) => orgsApi.removeMember(org.id, m.membership_id),
    onSuccess: (r, m) => { notify.ok(r); if (m.id === user.id) { qc.invalidateQueries({ queryKey: ['orgs'] }); navigate('/org') } else refresh() },
    onError: notify.err,
  })
  const save = useMutation({ mutationFn: () => orgsApi.update(org.id, settings), ...opts })
  const delOrg = useMutation({
    mutationFn: () => orgsApi.remove(org.id),
    onSuccess: (r) => { notify.ok(r); qc.invalidateQueries({ queryKey: ['orgs'] }); navigate('/org') }, onError: notify.err,
  })
  const copy = async (text) => { try { await navigator.clipboard.writeText(text); toast('Link copied') } catch { prompt('Copy this link:', text) } }

  return (
    <div className="grid-2">
      <div>
        <h2>Members</h2>
        <Loader query={members}>
          {(rows) => (
            <div className="card flat table-wrap">
              <table>
                <thead><tr><th>Name</th><th>Role</th><th>Joined</th><th></th></tr></thead>
                <tbody>{rows.map((m) => (
                  <tr key={m.membership_id}>
                    <td><b>{m.display_name}</b><br /><span className="small muted">@{m.username}</span></td>
                    <td>
                      {owner && m.role !== 'owner' ? (
                        <select value={m.role} onChange={(e) => changeRole.mutate({ id: m.membership_id, role: e.target.value })} style={{ width: 'auto' }}>
                          <option value="manager">manager</option><option value="reviewer">reviewer</option>
                        </select>
                      ) : <span className="tag on">{m.role}</span>}
                    </td>
                    <td className="small">{formatDate(m.joined_at)}</td>
                    <td>{m.role !== 'owner' && (owner || m.id === user.id) && (
                      <button className="btn-sm btn-ghost btn-danger" onClick={() => confirm(m.id === user.id ? 'Leave this organization?' : `Remove ${m.display_name}?`) && removeM.mutate(m)}>
                        {m.id === user.id ? 'Leave' : 'Remove'}
                      </button>
                    )}</td>
                  </tr>
                ))}</tbody>
              </table>
            </div>
          )}
        </Loader>
        <div className="card flat" style={{ marginTop: 16 }}>
          <h3>What each role can do</h3>
          <p className="small" style={{ margin: 0 }}><b>owner</b>: everything, including invitations and settings<br />
            <b>manager</b>: create and edit forms and groups, review applications, see analytics<br />
            <b>reviewer</b>: review applications and see analytics</p>
        </div>
      </div>

      {owner && (
        <aside className="stack">
          <div className="card">
            <h3>Invite a teammate</h3>
            <p className="small muted">Create a link and send it to them. They accept on the website or in our Telegram bot. Links expire after 7 days.</p>
            <div className="row">
              <select value={role} onChange={(e) => setRole(e.target.value)} style={{ flex: 1 }}>
                <option value="manager">as manager</option><option value="reviewer">as reviewer</option>
              </select>
              <button className="btn-primary" disabled={invite.isPending} onClick={() => invite.mutate()}>Create link</button>
            </div>
            <Loader query={invites}>
              {(rows) => rows.length > 0 && (
                <div style={{ marginTop: 14 }} className="stack">
                  {rows.map((i) => (
                    <div key={i.id} className="small" style={{ borderTop: '1px solid var(--line)', paddingTop: 10 }}>
                      <div className="row between"><span><b>{i.role}</b> · {i.status}</span><span className="muted">until {formatDate(i.expires_at)}</span></div>
                      {i.status === 'pending' && (
                        <div className="row" style={{ marginTop: 6 }}>
                          <button className="btn-sm" onClick={() => copy(i.link)}>Copy web link</button>
                          <button className="btn-sm" onClick={() => copy(i.telegram_link)}>Copy Telegram link</button>
                          <button className="btn-sm btn-ghost btn-danger" onClick={() => revoke.mutate(i.id)}>Revoke</button>
                        </div>
                      )}
                    </div>
                  ))}
                </div>
              )}
            </Loader>
          </div>
          <form className="card" onSubmit={(e) => { e.preventDefault(); save.mutate() }}>
            <h3>Settings</h3>
            <Field label="Name"><input value={settings.name} onChange={(e) => setSettings({ ...settings, name: e.target.value })} /></Field>
            <Field label="Description"><textarea value={settings.description} onChange={(e) => setSettings({ ...settings, description: e.target.value })} /></Field>
            <div className="row between">
              <button disabled={save.isPending}>Save</button>
              <button type="button" className="btn-ghost btn-danger btn-sm"
                onClick={() => confirm(`Delete ${org.name} with all its forms, applications and groups?`) && delOrg.mutate()}>Delete organization</button>
            </div>
          </form>
        </aside>
      )}
    </div>
  )
}
