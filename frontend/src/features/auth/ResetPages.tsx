import { useState } from 'react'
import type { FormEvent } from 'react'
import { Link, useNavigate, useSearchParams } from 'react-router-dom'
import { api, ApiRequestError } from '../../lib/api'

const input = 'mt-1 w-full rounded-xl border border-slate-300 px-3 py-3 text-base focus:border-brand focus:outline-none focus:ring-2 focus:ring-brand/30'

export function ForgotPasswordPage() {
  const [email, setEmail] = useState('')
  const [sent, setSent] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)

  async function onSubmit(e: FormEvent) {
    e.preventDefault()
    setBusy(true)
    setError(null)
    try {
      await api('/auth/password-reset/', { method: 'POST', body: { email } })
      setSent(true)
    } catch (err) {
      setError(err instanceof ApiRequestError ? err.message : 'Something went wrong.')
    } finally {
      setBusy(false)
    }
  }

  return (
    <main className="mx-auto max-w-md px-5 py-10">
      <h1 className="text-2xl font-black text-ink">Reset your password</h1>
      {sent ? (
        <p className="mt-4 text-slate-700" role="status">If an account exists for that email, a reset link is on its way.</p>
      ) : (
        <form onSubmit={onSubmit} className="mt-6 grid gap-4">
          <label className="text-sm font-semibold text-slate-700">Email
            <input className={input} type="email" required value={email} onChange={(e) => setEmail(e.target.value)} autoComplete="email" />
          </label>
          {error && <p role="alert" className="text-sm font-semibold text-red-700">{error}</p>}
          <button disabled={busy} className="rounded-xl bg-brand px-5 py-3 font-bold text-white disabled:opacity-60">{busy ? 'Sending…' : 'Send reset link'}</button>
        </form>
      )}
      <p className="mt-5 text-sm"><Link className="font-bold text-brand underline" to="/login">Back to sign in</Link></p>
    </main>
  )
}

export function ResetPasswordPage() {
  const [params] = useSearchParams()
  const navigate = useNavigate()
  const [password, setPassword] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)

  async function onSubmit(e: FormEvent) {
    e.preventDefault()
    setBusy(true)
    setError(null)
    try {
      await api('/auth/password-reset/confirm/', { method: 'POST', body: { uid: params.get('uid') ?? '', token: params.get('token') ?? '', password } })
      navigate('/login')
    } catch (err) {
      setError(err instanceof ApiRequestError ? err.message : 'Something went wrong.')
    } finally {
      setBusy(false)
    }
  }

  return (
    <main className="mx-auto max-w-md px-5 py-10">
      <h1 className="text-2xl font-black text-ink">Choose a new password</h1>
      <form onSubmit={onSubmit} className="mt-6 grid gap-4">
        <label className="text-sm font-semibold text-slate-700">New password
          <input className={input} type="password" required value={password} onChange={(e) => setPassword(e.target.value)} autoComplete="new-password" />
        </label>
        {error && <p role="alert" className="text-sm font-semibold text-red-700">{error}</p>}
        <button disabled={busy} className="rounded-xl bg-brand px-5 py-3 font-bold text-white disabled:opacity-60">{busy ? 'Saving…' : 'Save password'}</button>
      </form>
    </main>
  )
}
