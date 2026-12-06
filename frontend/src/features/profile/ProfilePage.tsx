import { CalendarDays, ChevronRight, FileText, Info, LogOut, Pencil, Share2, ShieldCheck } from 'lucide-react'
import type { LucideIcon } from 'lucide-react'
import { useState } from 'react'
import type { FormEvent, ReactNode } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { ApiRequestError } from '../../lib/api'
import { daysUntil, getExamDate, setExamDate } from '../../lib/examDate'
import { toast } from '../../lib/toast'
import { APP_VERSION } from '../../lib/version'
import { useAuth } from '../auth/AuthContext'

function Row({ icon: Icon, label, hint, to, onClick, danger }: { icon: LucideIcon; label: string; hint?: ReactNode; to?: string; onClick?: () => void; danger?: boolean }) {
  const cls = `flex w-full items-center gap-4 px-4 py-3.5 text-left ${danger ? 'text-red-700' : 'text-ink'}`
  const body = (
    <>
      <span className={`grid h-9 w-9 flex-none place-items-center rounded-xl ${danger ? 'bg-red-50' : 'bg-slate-100'}`}><Icon size={18} aria-hidden="true" /></span>
      <span className="flex-1 font-semibold">{label}</span>
      {hint && <span className="text-sm text-slate-500">{hint}</span>}
      {!danger && <ChevronRight size={18} className="text-slate-400" aria-hidden="true" />}
    </>
  )
  return to ? <Link to={to} className={cls}>{body}</Link> : <button type="button" onClick={onClick} className={cls}>{body}</button>
}

export default function ProfilePage() {
  const { user, logout, updateName } = useAuth()
  const navigate = useNavigate()
  const [editing, setEditing] = useState(false)
  const [name, setName] = useState(user?.display_name ?? '')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [date, setDate] = useState(getExamDate() ?? '')
  if (!user) return null

  const shown = user.display_name || user.email.split('@')[0]
  const days = date ? daysUntil(date) : null

  async function saveName(e: FormEvent) {
    e.preventDefault()
    setBusy(true)
    setError(null)
    try {
      await updateName(name.trim())
      setEditing(false)
      toast('Name saved')
    } catch (err) {
      setError(err instanceof ApiRequestError ? err.message : 'Could not save. Check your connection.')
    } finally {
      setBusy(false)
    }
  }

  function onDate(value: string) {
    setDate(value)
    setExamDate(value || null)
  }

  async function share() {
    const text = 'Practise for JAMB with EXAMORA: timed exams, clear explanations and an AI tutor.'
    try {
      if (navigator.share) await navigator.share({ title: 'EXAMORA', text })
      else {
        await navigator.clipboard.writeText(text)
        toast('Copied to clipboard')
      }
    } catch { /* the share sheet was closed: nothing to do */ }
  }

  async function signOut() {
    await logout()
    navigate('/login', { replace: true })
  }

  return (
    <main className="mx-auto max-w-md px-5 pb-10 pt-5">
      <section className="rounded-3xl bg-gradient-to-br from-ink to-brand p-5 text-white shadow-soft">
        <div className="flex items-center gap-4">
          <span className="grid h-16 w-16 flex-none place-items-center rounded-2xl bg-mint text-2xl font-black text-ink" aria-hidden="true">{shown[0]?.toUpperCase()}</span>
          <div className="min-w-0 flex-1">
            {editing ? (
              <form onSubmit={saveName} className="flex gap-2">
                <input value={name} onChange={(e) => setName(e.target.value)} maxLength={80} aria-label="Your name" className="min-w-0 flex-1 rounded-xl px-3 py-2 text-base text-ink" autoFocus />
                <button disabled={busy} className="rounded-xl bg-mint px-3 py-2 text-sm font-black text-ink disabled:opacity-60">Save</button>
              </form>
            ) : (
              <p className="flex items-center gap-2 text-xl font-black">
                <span className="truncate">{shown}</span>
                <button type="button" onClick={() => setEditing(true)} aria-label="Edit name" className="rounded-lg p-1.5 text-mint"><Pencil size={16} /></button>
              </p>
            )}
            <p className="truncate text-sm text-slate-200">{user.email}</p>
          </div>
        </div>
        {error && <p role="alert" className="mt-3 rounded-xl bg-red-50 px-3 py-2 text-sm font-semibold text-red-700">{error}</p>}
      </section>

      <h2 className="mt-7 text-xs font-black uppercase tracking-widest text-slate-500">My exam</h2>
      <div className="mt-3 rounded-2xl border border-slate-200 bg-white p-4">
        <label className="flex items-center gap-3 text-sm font-semibold text-slate-700">
          <CalendarDays size={20} className="text-brand" aria-hidden="true" />
          <span className="flex-1">Exam date</span>
          <input type="date" value={date} onChange={(e) => onDate(e.target.value)} className="rounded-lg border border-slate-300 px-2 py-1.5 text-sm" />
        </label>
        <p className="mt-2 text-sm text-slate-500">
          {days === null ? 'Set it to see a countdown on your home screen.' : days >= 0 ? `${days} day${days === 1 ? '' : 's'} to go.` : 'That date has passed.'}
          {date && <button type="button" onClick={() => onDate('')} className="ml-2 font-bold text-brand underline">Clear</button>}
        </p>
      </div>

      <h2 className="mt-7 text-xs font-black uppercase tracking-widest text-slate-500">More</h2>
      <div className="mt-3 divide-y divide-slate-100 overflow-hidden rounded-2xl border border-slate-200 bg-white">
        <Row icon={Share2} label="Share EXAMORA" onClick={() => void share()} />
        <Row icon={ShieldCheck} label="Privacy policy" to="/privacy" />
        <Row icon={FileText} label="Terms and conditions" to="/terms" />
        <Row icon={Info} label="About" hint={`v${APP_VERSION}`} onClick={() => toast(`EXAMORA v${APP_VERSION}`)} />
      </div>

      <div className="mt-6 overflow-hidden rounded-2xl border border-red-100 bg-white">
        <Row icon={LogOut} label="Sign out" onClick={() => void signOut()} danger />
      </div>
      <p className="mt-6 text-center text-xs text-slate-400">EXAMORA is an independent study platform and is not affiliated with any examination body.</p>
    </main>
  )
}
