import { MailCheck } from 'lucide-react'
import { useEffect, useState } from 'react'
import type { FormEvent } from 'react'
import { Link, Navigate, useNavigate, useSearchParams } from 'react-router-dom'
import { inputClass } from '../../components/PasswordField'
import { api, ApiRequestError } from '../../lib/api'
import { toast } from '../../lib/toast'
import { useAuth } from './AuthContext'

const COOLDOWN_SECONDS = 30

export default function VerifyEmailPage() {
  const { user, verifyEmail } = useAuth()
  const navigate = useNavigate()
  const [params] = useSearchParams()
  const email = params.get('email') ?? ''
  const [code, setCode] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [wait, setWait] = useState(COOLDOWN_SECONDS)

  useEffect(() => {
    if (wait <= 0) return
    const t = setTimeout(() => setWait((w) => w - 1), 1000)
    return () => clearTimeout(t)
  }, [wait])

  if (user) return <Navigate to="/" replace />
  if (!email) return <Navigate to="/register" replace />

  async function submit(value: string) {
    setBusy(true)
    setError(null)
    try {
      await verifyEmail(email, value)
      navigate('/', { replace: true })
    } catch (err) {
      setError(err instanceof ApiRequestError ? err.message : 'Could not reach the server. Try again.')
      setCode('')
    } finally {
      setBusy(false)
    }
  }

  function onChange(raw: string) {
    const digits = raw.replace(/\D/g, '').slice(0, 6)
    setCode(digits)
    if (digits.length === 6 && !busy) void submit(digits)
  }

  async function resend() {
    setWait(COOLDOWN_SECONDS)
    try {
      await api('/auth/native/resend-code/', { method: 'POST', body: { email } })
      toast('New code sent')
    } catch {
      toast('Could not send a new code. Try again soon.')
    }
  }

  return (
    <main className="mx-auto max-w-md px-5 py-8">
      <span className="grid h-14 w-14 place-items-center rounded-2xl bg-mint text-ink"><MailCheck size={28} /></span>
      <h1 className="mt-4 text-2xl font-black text-ink">Check your email</h1>
      <p className="mt-2 text-slate-600">We sent a 6-digit code to <b className="break-all text-ink">{email}</b>. It expires in 15 minutes.</p>
      <form onSubmit={(e: FormEvent) => { e.preventDefault(); if (code.length === 6) void submit(code) }} className="mt-6 grid gap-4">
        <label className="text-sm font-semibold text-slate-700">Confirmation code
          <input
            className={`${inputClass} text-center text-2xl font-black tracking-[0.5em]`}
            inputMode="numeric"
            autoComplete="one-time-code"
            maxLength={6}
            value={code}
            onChange={(e) => onChange(e.target.value)}
            aria-describedby="code-help"
          />
        </label>
        {error && <p role="alert" className="rounded-xl bg-red-50 px-3 py-2 text-sm font-semibold text-red-700">{error}</p>}
        <button disabled={busy || code.length !== 6} className="rounded-xl bg-brand px-5 py-3 text-base font-bold text-white disabled:opacity-60">{busy ? 'Checking…' : 'Confirm'}</button>
      </form>
      <p id="code-help" className="mt-4 text-sm text-slate-600">
        Did not get it? Check your spam folder, or{' '}
        <button type="button" disabled={wait > 0} onClick={() => void resend()} className="font-bold text-brand underline disabled:text-slate-400 disabled:no-underline">
          {wait > 0 ? `resend in ${wait}s` : 'send a new code'}
        </button>.
      </p>
      <p className="mt-3 text-sm"><Link className="font-bold text-brand underline" to="/login" replace>Back to sign in</Link></p>
    </main>
  )
}
