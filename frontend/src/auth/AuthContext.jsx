// Who is logged in. Any component can call useAuth() to get the user and signIn/signOut.
import { createContext, useContext, useEffect } from 'react'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { authApi } from '../api/auth'
import { getToken, setToken } from '../api/client'

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const qc = useQueryClient()
  const me = useQuery({
    queryKey: ['me'],
    queryFn: () => (getToken() ? authApi.me() : null),
    staleTime: 60_000,
    retry: false,
  })

  // Forget every cached page except "me" (used after login, logout, account deletion)
  const clearOtherData = () => qc.removeQueries({ predicate: (q) => q.queryKey[0] !== 'me' })

  useEffect(() => {
    // api/client.js fires this event when the server says the session expired
    const onLogout = () => { qc.setQueryData(['me'], null); clearOtherData() }
    window.addEventListener('beav:logout', onLogout)
    return () => window.removeEventListener('beav:logout', onLogout)
  }, [qc])

  // Local logout without calling the server (also used after deleting the account)
  const forget = () => {
    setToken(null)
    qc.setQueryData(['me'], null)
    clearOtherData()
  }

  const value = {
    user: me.data || null,
    loading: me.isLoading,
    signIn(token, user) {
      setToken(token)
      qc.setQueryData(['me'], user) // keep the 'me' query alive (pages are watching it)
      clearOtherData()
    },
    async signOut() {
      try { await authApi.logout() } catch { /* already gone */ }
      forget()
    },
    forget,
    refresh: () => qc.invalidateQueries({ queryKey: ['me'] }),
  }
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export const useAuth = () => useContext(AuthContext)

// The start page for each kind of account
export function homeFor(user) {
  if (!user) return '/'
  if (!user.is_verified && !user.is_platform_admin) return '/verify'
  return user.account_type === 'volunteer' ? '/discover' : '/org'
}
