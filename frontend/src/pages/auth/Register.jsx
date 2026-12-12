// Create a volunteer or organization account (FR-01). No email or phone is asked (FR-14).
import { useState } from 'react'
import { Link, useNavigate, useSearchParams } from 'react-router-dom'
import { useMutation } from '@tanstack/react-query'
import { authApi } from '../../api/auth'
import { useAuth } from '../../auth/AuthContext'
import { ErrorBox, Field } from '../../components/ui'
import { safeNext } from './safeNext'

export default function Register() {
  const { signIn } = useAuth()
  const [params] = useSearchParams()
  const navigate = useNavigate()
  const [form, setForm] = useState({
    username: '', display_name: '', password: '',
    account_type: params.get('type') === 'organization' || params.get('next')?.startsWith('/invite') ? 'organization' : 'volunteer',
  })
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value })
  const m = useMutation({
    mutationFn: () => authApi.register(form),
    onSuccess: (res) => {
      signIn(res.data.token, res.data.user)
      const next = safeNext(params)
      navigate(`/verify${next ? `?next=${encodeURIComponent(next)}` : ''}`, { replace: true })
    },
  })
  return (
    <div className="card auth-card">
      <img className="mascot" src="/beav.png" alt="" />
      <h1 style={{ textAlign: 'center' }}>Join beav</h1>
      <form onSubmit={(e) => { e.preventDefault(); m.mutate() }}>
        <ErrorBox error={m.error} />
        <Field label="I am">
          <div className="segmented" style={{ width: '100%' }}>
            {[['volunteer', 'A volunteer'], ['organization', 'An organization']].map(([v, l]) => (
              <button type="button" key={v} className={form.account_type === v ? 'on' : ''} style={{ flex: 1, justifyContent: 'center' }}
                onClick={() => setForm({ ...form, account_type: v })}>{l}</button>
            ))}
          </div>
        </Field>
        <Field label={form.account_type === 'organization' ? 'Your name or team name' : 'Your name'} hint="shown to others">
          <input value={form.display_name} onChange={set('display_name')} required minLength={2} />
        </Field>
        <Field label="Username" hint="letters, numbers, _ and .">
          <input autoComplete="username" value={form.username} onChange={set('username')} required minLength={3} pattern="[a-zA-Z0-9_.]+" />
        </Field>
        <Field label="Password" hint="at least 8 characters">
          <input type="password" autoComplete="new-password" value={form.password} onChange={set('password')} required minLength={8} />
        </Field>
        <p className="small muted">We don't ask for your email or phone. Next, you'll verify with Telegram.</p>
        <button className="btn-primary" style={{ width: '100%', justifyContent: 'center' }} disabled={m.isPending}>
          {m.isPending ? 'Creating…' : 'Create account'}
        </button>
      </form>
      <p className="small muted" style={{ textAlign: 'center', marginTop: 14 }}>
        Already have an account? <Link to="/login">Log in</Link>
      </p>
    </div>
  )
}
