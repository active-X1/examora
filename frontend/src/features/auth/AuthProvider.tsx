import { useCallback, useEffect, useMemo, useState } from 'react'
import type { ReactNode } from 'react'
import { api, ApiRequestError } from '../../lib/api'
import type { User } from '../../types/api'
import { AuthContext } from './AuthContext'
import type { AuthState } from './AuthContext'

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    api<User>('/auth/me/')
      .then(setUser)
      .catch((e: unknown) => {
        if (!(e instanceof ApiRequestError) || e.status >= 500) console.error(e)
        setUser(null)
      })
      .finally(() => setLoading(false))
  }, [])

  const login = useCallback(async (email: string, password: string) => {
    setUser(await api<User>('/auth/login/', { method: 'POST', body: { email, password } }))
  }, [])
  const register = useCallback(async (email: string, password: string, display_name: string) => {
    setUser(await api<User>('/auth/register/', { method: 'POST', body: { email, password, display_name } }))
  }, [])
  const logout = useCallback(async () => {
    await api('/auth/logout/', { method: 'POST' })
    setUser(null)
  }, [])

  const value = useMemo<AuthState>(
    () => ({ user, loading, login, register, logout }),
    [user, loading, login, register, logout],
  )
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}
