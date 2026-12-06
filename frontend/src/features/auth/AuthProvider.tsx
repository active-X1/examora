import { useCallback, useEffect, useMemo, useState } from 'react'
import type { ReactNode } from 'react'
import { api, ApiRequestError, IS_NATIVE, tokenStore } from '../../lib/api'
import type { User } from '../../types/api'
import { AuthContext } from './AuthContext'
import type { AuthState } from './AuthContext'

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    if (IS_NATIVE && !tokenStore.get()) { // fresh install or signed out: nothing to check
      setLoading(false)
      return
    }
    api<User>('/auth/me/')
      .then(setUser)
      .catch((e: unknown) => {
        if (!(e instanceof ApiRequestError) || e.status >= 500) console.error(e)
        // A rejected token is dead; a network failure is not, so keep the token for the next launch.
        if (IS_NATIVE && e instanceof ApiRequestError && (e.status === 401 || e.status === 403)) tokenStore.clear()
        setUser(null)
      })
      .finally(() => setLoading(false))
  }, [])

  const login = useCallback(async (email: string, password: string) => {
    if (IS_NATIVE) {
      const r = await api<{ token: string; user: User }>('/auth/native/login/', { method: 'POST', body: { email, password } })
      tokenStore.set(r.token)
      setUser(r.user)
      return
    }
    setUser(await api<User>('/auth/login/', { method: 'POST', body: { email, password } }))
  }, [])
  const register = useCallback(async (email: string, password: string, display_name: string) => {
    if (IS_NATIVE) {
      const r = await api<{ token?: string; user?: User; verification_required?: boolean }>('/auth/native/register/', {
        method: 'POST',
        body: { email, password, display_name },
      })
      if (r.verification_required) return { verificationRequired: true }
      if (r.token && r.user) {
        tokenStore.set(r.token)
        setUser(r.user)
      }
      return { verificationRequired: false }
    }
    setUser(await api<User>('/auth/register/', { method: 'POST', body: { email, password, display_name } }))
    return { verificationRequired: false }
  }, [])
  const verifyEmail = useCallback(async (email: string, code: string) => {
    const r = await api<{ token: string; user: User }>('/auth/native/verify-email/', { method: 'POST', body: { email, code } })
    tokenStore.set(r.token)
    setUser(r.user)
  }, [])
  const updateName = useCallback(async (name: string) => {
    setUser(await api<User>('/auth/me/', { method: 'PATCH', body: { display_name: name } }))
  }, [])
  const logout = useCallback(async () => {
    if (IS_NATIVE) {
      try {
        await api('/auth/logout/', { method: 'POST' })
      } catch {
        // offline: still sign out on this device; the server token is revoked on the next password reset
      }
      tokenStore.clear()
      setUser(null)
      return
    }
    await api('/auth/logout/', { method: 'POST' })
    setUser(null)
  }, [])

  const value = useMemo<AuthState>(
    () => ({ user, loading, login, register, verifyEmail, updateName, logout }),
    [user, loading, login, register, verifyEmail, updateName, logout],
  )
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}
