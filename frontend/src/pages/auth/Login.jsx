// Log in with username + password (FR-01)
import { useState } from 'react'
import { Link, Navigate, useNavigate, useSearchParams } from 'react-router-dom'
import { useMutation } from '@tanstack/react-query'
import { authApi } from '../../api/auth'
import { homeFor, useAuth } from '../../auth/AuthContext'
import { ErrorBox, Field } from '../../components/ui'
import { safeNext } from './safeNext'

export default function Login() {
  const { signIn, user } = useAuth()
  const [params] = useSearchParams()
  const navigate = useNavigate()
  const [form, setForm] = useState({ username: '', password: '' })
  const m = useMutation({
    mutationFn: () => authApi.login(form),
    onSuccess: (res) => {
      signIn(res.data.token, res.data.user)
      navigate(safeNext(params) || homeFor(res.data.user), { replace: true })
    },
  })
  if (user && !m.isSuccess) return <Navigate to={homeFor(user)} replace />
  return (
    <div className="card auth-card">
      <img className="mascot" src="/beav.png" alt="" />
      <h1 style={{ textAlign: 'center' }}>Welcome back</h1>
      <form onSubmit={(e) => { e.preventDefault(); m.mutate() }}>
        <ErrorBox error={m.error} />
        <Field label="Username">
          <input autoComplete="username" value={form.username} onChange={(e) => setForm({ ...form, username: e.target.value })} required />
        </Field>
        <Field label="Password">
          <input type="password" autoComplete="current-password" value={form.password}
            onChange={(e) => setForm({ ...form, password: e.target.value })} required />
        </Field>
        <button className="btn-primary" style={{ width: '100%', justifyContent: 'center' }} disabled={m.isPending}>
          {m.isPending ? 'Logging in…' : 'Log in'}
        </button>
      </form>
      <p className="small muted" style={{ textAlign: 'center', marginTop: 14 }}>
        New here? <Link to={`/register${params.get('next') ? `?next=${encodeURIComponent(params.get('next'))}` : ''}`}>Create an account</Link>
      </p>
    </div>
  )
}
