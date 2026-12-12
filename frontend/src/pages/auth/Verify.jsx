// Link a Telegram account: one Telegram account = one beav account (FR-09)
import { useEffect, useState } from 'react'
import { Navigate, useNavigate, useSearchParams } from 'react-router-dom'
import { useMutation, useQuery } from '@tanstack/react-query'
import { authApi } from '../../api/auth'
import { homeFor, useAuth } from '../../auth/AuthContext'
import { ErrorBox, Spinner, useToast } from '../../components/ui'
import { safeNext } from './safeNext'

export default function Verify() {
  const { user, loading, refresh } = useAuth()
  const [params] = useSearchParams()
  const navigate = useNavigate()
  const toast = useToast()
  const [tgId, setTgId] = useState('')
  const status = useQuery({
    queryKey: ['telegram-status'],
    queryFn: authApi.telegramStatus,
    enabled: !!user && !user.is_verified,
    refetchInterval: 4000, // notices when the real bot verified you
  })
  const done = () => {
    refresh()
    toast('Your account is verified 🎉')
    navigate(safeNext(params) || homeFor({ ...user, is_verified: true }), { replace: true })
  }
  useEffect(() => { if (status.data?.verified) done() }, [status.data?.verified]) // eslint-disable-line
  const dev = useMutation({ mutationFn: () => authApi.devVerify(tgId), onSuccess: done })

  if (loading) return <Spinner />
  if (!user) return <Navigate to="/login" replace />
  if (user.is_verified) return <Navigate to={homeFor(user)} replace />
  const v = status.data
  return (
    <div className="card auth-card" style={{ maxWidth: 480 }}>
      <img className="mascot" src="/beav.png" alt="" />
      <h1 style={{ textAlign: 'center' }}>Verify with Telegram</h1>
      <p className="muted" style={{ textAlign: 'center' }}>
        One quick step so every beav account belongs to a real person. Each Telegram account can be linked to only one beav account.
      </p>
      {!v ? <Spinner /> : (
        <div className="stack">
          <a className="btn btn-primary" style={{ width: '100%', justifyContent: 'center' }} href={v.bot_link} target="_blank" rel="noreferrer">
            Open @{v.bot_username} in Telegram
          </a>
          <p className="small muted" style={{ textAlign: 'center' }}>
            Press <b>Start</b> in the bot. If it asks for a code, send:
          </p>
          <div className="code">{v.code}</div>
          <p className="small muted" style={{ textAlign: 'center' }}>This page updates by itself once the bot confirms.</p>
          {v.dev_mode && (
            <div className="notice warn">
              <b>Development mode</b>
              <p className="small" style={{ margin: '4px 0 10px' }}>No bot running? Simulate the bot with any numeric Telegram ID.</p>
              <ErrorBox error={dev.error} />
              <form className="row" onSubmit={(e) => { e.preventDefault(); dev.mutate() }}>
                <input style={{ flex: 1 }} placeholder="e.g. 123456789" value={tgId} onChange={(e) => setTgId(e.target.value.replace(/\D/g, ''))} />
                <button disabled={!tgId || dev.isPending}>Simulate</button>
              </form>
            </div>
          )}
        </div>
      )}
    </div>
  )
}
