import { GraduationCap } from 'lucide-react'
import { useState } from 'react'
import type { FormEvent } from 'react'
import { Link, Navigate, useNavigate } from 'react-router-dom'
import PasswordField, { inputClass } from '../../components/PasswordField'
import { ApiRequestError } from '../../lib/api'
import { useAuth } from './AuthContext'

export default function AuthPage({ mode }: { mode: 'login' | 'register' }) {
  const { user, login, register } = useAuth()
  const navigate = useNavigate()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [confirm, setConfirm] = useState('')
  const [displayName, setDisplayName] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  if (user) return <Navigate to="/" replace />

  const goVerify = () => navigate(`/verify?email=${encodeURIComponent(email.trim().toLowerCase())}`, { replace: true })

  async function onSubmit(e: FormEvent) {
    e.preventDefault()
    setError(null)
    if (mode === 'register' && password !== confirm) {
      setError('The two passwords do not match.')
      return
    }
    setBusy(true)
    try {
      if (mode === 'login') await login(email, password)
      else {
        const result = await register(email, password, displayName)
        if (result.verificationRequired) {
          goVerify()
          return
        }
      }
      navigate('/', { replace: true })
    } catch (err) {
      if (err instanceof ApiRequestError && err.code === 'EMAIL_NOT_VERIFIED') {
        goVerify()
        return
      }
      if (err instanceof ApiRequestError) {
        const first = Object.values(err.fields).flat()[0]
        setError(typeof first === 'string' ? first : err.message)
      } else setError('Something went wrong. Check your connection and try again.')
    } finally {
      setBusy(false)
    }
  }

  return (
    <main className="mx-auto max-w-md px-5 py-8">
      <div className="rounded-3xl bg-ink p-6 text-white">
        <span className="grid h-11 w-11 place-items-center rounded-2xl bg-mint text-ink"><GraduationCap size={24} /></span>
        <h1 className="mt-4 text-2xl font-black">{mode === 'login' ? 'Welcome back' : 'Create your account'}</h1>
        <p className="mt-1 text-sm text-slate-300">{mode === 'login' ? 'Sign in to continue your practice.' : 'Free to use. We will email you a code to confirm it is you.'}</p>
      </div>
      <form onSubmit={onSubmit} className="mt-6 grid gap-4" noValidate>
        {mode === 'register' && (
          <label className="text-sm font-semibold text-slate-700">Name (optional)
            <input className={inputClass} value={displayName} onChange={(e) => setDisplayName(e.target.value)} autoComplete="name" />
          </label>
        )}
        <label className="text-sm font-semibold text-slate-700">Email
          <input className={inputClass} type="email" required value={email} onChange={(e) => setEmail(e.target.value)} autoComplete="email" />
        </label>
        <PasswordField label="Password" value={password} onChange={setPassword} autoComplete={mode === 'login' ? 'current-password' : 'new-password'} />
        {mode === 'register' && <PasswordField label="Confirm password" value={confirm} onChange={setConfirm} autoComplete="new-password" />}
        {error && <p role="alert" className="rounded-xl bg-red-50 px-3 py-2 text-sm font-semibold text-red-700">{error}</p>}
        <button disabled={busy} className="rounded-xl bg-brand px-5 py-3 text-base font-bold text-white disabled:opacity-60">
          {busy ? 'Please wait…' : mode === 'login' ? 'Sign in' : 'Create account'}
        </button>
      </form>
      {mode === 'login' && <p className="mt-4 text-sm"><Link className="font-bold text-brand underline" to="/forgot-password">Forgot your password?</Link></p>}
      <p className="mt-5 text-sm text-slate-600">
        {mode === 'login' ? 'New to EXAMORA? ' : 'Already have an account? '}
        <Link className="font-bold text-brand underline" to={mode === 'login' ? '/register' : '/login'} replace>
          {mode === 'login' ? 'Create an account' : 'Sign in'}
        </Link>
      </p>
    </main>
  )
}
