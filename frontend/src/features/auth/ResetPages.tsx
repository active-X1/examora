import { useState } from 'react'
import type { FormEvent } from 'react'
import { Link, useNavigate, useSearchParams } from 'react-router-dom'
import PasswordField from '../../components/PasswordField'
import { api, ApiRequestError, IS_NATIVE } from '../../lib/api'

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
      await api(IS_NATIVE ? '/auth/native/password-reset/' : '/auth/password-reset/', { method: 'POST', body: { email } })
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
        <div className="mt-4 text-slate-700" role="status">
          <p>{IS_NATIVE ? 'If an account exists for that email, a reset code is on its way.' : 'If an account exists for that email, a reset link is on its way.'}</p>
          {IS_NATIVE && <p className="mt-3"><Link className="font-bold text-brand underline" to="/reset-password">Enter reset code</Link></p>}
        </div>
      ) : (
        <form onSubmit={onSubmit} className="mt-6 grid gap-4">
          <label className="text-sm font-semibold text-slate-700">Email
            <input className={input} type="email" required value={email} onChange={(e) => setEmail(e.target.value)} autoComplete="email" />
          </label>
          {error && <p role="alert" className="text-sm font-semibold text-red-700">{error}</p>}
          <button disabled={busy} className="rounded-xl bg-brand px-5 py-3 font-bold text-white disabled:opacity-60">{busy ? 'Sending…' : IS_NATIVE ? 'Send reset code' : 'Send reset link'}</button>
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
  const [confirm, setConfirm] = useState('')
  const [code, setCode] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)

  async function onSubmit(e: FormEvent) {
    e.preventDefault()
    setError(null)
    if (password !== confirm) {
      setError('The two passwords do not match.')
      return
    }
    setBusy(true)
    try {
      if (IS_NATIVE) await api('/auth/native/password-reset/confirm/', { method: 'POST', body: { code: code.trim(), password } })
      else await api('/auth/password-reset/confirm/', { method: 'POST', body: { uid: params.get('uid') ?? '', token: params.get('token') ?? '', password } })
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
        {IS_NATIVE && (
          <label className="text-sm font-semibold text-slate-700">Reset code from your email
            <input className={input} required value={code} onChange={(e) => setCode(e.target.value)} autoComplete="one-time-code" autoCapitalize="none" spellCheck={false} />
          </label>
        )}
        <PasswordField label="New password" value={password} onChange={setPassword} autoComplete="new-password" />
        <PasswordField label="Confirm new password" value={confirm} onChange={setConfirm} autoComplete="new-password" />
        {error && <p role="alert" className="text-sm font-semibold text-red-700">{error}</p>}
        <button disabled={busy} className="rounded-xl bg-brand px-5 py-3 font-bold text-white disabled:opacity-60">{busy ? 'Saving…' : 'Save password'}</button>
      </form>
    </main>
  )
}
