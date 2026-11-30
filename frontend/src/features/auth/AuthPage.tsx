import { useState } from 'react'
import type { FormEvent } from 'react'
import { Link, Navigate, useNavigate } from 'react-router-dom'
import { ApiRequestError } from '../../lib/api'
import { useAuth } from './AuthContext'

export default function AuthPage({ mode }: { mode: 'login' | 'register' }) {
  const { user, login, register } = useAuth()
  const navigate = useNavigate()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [displayName, setDisplayName] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  if (user) return <Navigate to="/practice" replace />

  async function onSubmit(e: FormEvent) {
    e.preventDefault()
    setBusy(true)
    setError(null)
    try {
      if (mode === 'login') await login(email, password)
      else await register(email, password, displayName)
      navigate('/practice')
    } catch (err) {
      if (err instanceof ApiRequestError) {
        const first = Object.values(err.fields).flat()[0]
        setError(typeof first === 'string' ? first : err.message)
      } else setError('Something went wrong.')
    } finally {
      setBusy(false)
    }
  }

  const input = 'mt-1 w-full rounded-xl border border-slate-300 px-3 py-3 text-base focus:border-brand focus:outline-none focus:ring-2 focus:ring-brand/30'
  return (
    <main className="mx-auto max-w-md px-5 py-10">
      <h1 className="text-2xl font-black text-ink">{mode === 'login' ? 'Sign in' : 'Create your account'}</h1>
      <form onSubmit={onSubmit} className="mt-6 grid gap-4" noValidate>
        {mode === 'register' && (
          <label className="text-sm font-semibold text-slate-700">Name (optional)
            <input className={input} value={displayName} onChange={(e) => setDisplayName(e.target.value)} autoComplete="name" />
          </label>
        )}
        <label className="text-sm font-semibold text-slate-700">Email
          <input className={input} type="email" required value={email} onChange={(e) => setEmail(e.target.value)} autoComplete="email" />
        </label>
        <label className="text-sm font-semibold text-slate-700">Password
          <input className={input} type="password" required value={password} onChange={(e) => setPassword(e.target.value)} autoComplete={mode === 'login' ? 'current-password' : 'new-password'} />
        </label>
        {error && <p role="alert" className="rounded-xl bg-red-50 px-3 py-2 text-sm font-semibold text-red-700">{error}</p>}
        <button disabled={busy} className="rounded-xl bg-brand px-5 py-3 text-base font-bold text-white disabled:opacity-60">
          {busy ? 'Please wait…' : mode === 'login' ? 'Sign in' : 'Create account'}
        </button>
      </form>
      {mode === 'login' && <p className="mt-4 text-sm"><Link className="font-bold text-brand underline" to="/forgot-password">Forgot your password?</Link></p>}
      <p className="mt-5 text-sm text-slate-600">
        {mode === 'login' ? 'New to EXAMORA? ' : 'Already have an account? '}
        <Link className="font-bold text-brand underline" to={mode === 'login' ? '/register' : '/login'}>
          {mode === 'login' ? 'Create an account' : 'Sign in'}
        </Link>
      </p>
    </main>
  )
}
