import { BarChart3, ChevronRight, Lightbulb, ListChecks, Sparkles, Timer } from 'lucide-react'
import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../../lib/api'
import { daysUntil, getExamDate } from '../../lib/examDate'
import { subjectName, useSubjects } from '../../lib/useSubjects'
import type { History } from '../../types/api'
import { useAuth } from '../auth/AuthContext'

export default function HomePage() {
  const { user } = useAuth()
  const [history, setHistory] = useState<History | null>(null)
  const subjects = useSubjects()
  const examDate = getExamDate()
  const days = examDate ? daysUntil(examDate) : null
  const first = (user?.display_name || user?.email.split('@')[0] || 'there').split(' ')[0]

  useEffect(() => {
    api<History>('/history/').then(setHistory).catch(() => setHistory(null))
  }, [])

  const recent = history?.exams.slice(0, 3) ?? []

  return (
    <main className="mx-auto max-w-md px-5 pb-10 pt-5">
      <h1 className="text-2xl font-black text-ink">Hi {first}</h1>
      <p className="text-slate-600">What shall we work on today?</p>

      <section className="mt-5 overflow-hidden rounded-3xl bg-gradient-to-br from-ink to-brand p-5 text-white shadow-soft" aria-label="Exam countdown">
        {days !== null && days >= 0 ? (
          <p><span className="text-5xl font-black">{days}</span> <span className="text-slate-200">{days === 1 ? 'day' : 'days'} to your exam</span></p>
        ) : days !== null ? (
          <p className="text-lg font-bold">Your exam date has passed. Set a new one.</p>
        ) : (
          <p className="text-lg font-bold">Set your exam date to start a countdown.</p>
        )}
        <div className="mt-4 flex flex-wrap items-center gap-3">
          <Link to="/study/exam" className="inline-flex items-center gap-2 rounded-xl bg-white px-4 py-2.5 text-sm font-black text-ink"><Timer size={18} aria-hidden="true" /> Take an exam</Link>
          <Link to="/profile" className="text-sm font-bold text-mint underline">{days === null ? 'Set date' : 'Change date'}</Link>
        </div>
      </section>

      <h2 className="mt-7 text-xs font-black uppercase tracking-widest text-slate-500">Study modes</h2>
      <div className="mt-3 grid grid-cols-2 gap-3">
        <Link to="/study/exam" className="rounded-3xl bg-ink p-4 text-white">
          <span className="grid h-10 w-10 place-items-center rounded-xl bg-white/10 text-mint"><Timer size={20} aria-hidden="true" /></span>
          <p className="mt-6 font-black">Timed exam</p>
          <p className="mt-1 text-sm text-slate-300">Race the clock on one subject.</p>
        </Link>
        <Link to="/study/practice" className="rounded-3xl bg-brand p-4 text-white">
          <span className="grid h-10 w-10 place-items-center rounded-xl bg-white/15 text-white"><ListChecks size={20} aria-hidden="true" /></span>
          <p className="mt-6 font-black">Practice</p>
          <p className="mt-1 text-sm text-indigo-100">No timer. Learn as you go.</p>
        </Link>
      </div>

      <h2 className="mt-7 text-xs font-black uppercase tracking-widest text-slate-500">Tools</h2>
      <div className="mt-3 grid grid-cols-3 gap-3">
        {[
          { to: '/ai', label: 'AI tutor', Icon: Sparkles },
          { to: '/results', label: 'Results', Icon: BarChart3 },
          { to: '/tips', label: 'Tips', Icon: Lightbulb },
        ].map(({ to, label, Icon }) => (
          <Link key={to} to={to} className="flex flex-col items-center gap-2 rounded-2xl border border-slate-200 bg-white px-2 py-4 text-sm font-bold text-ink">
            <span className="grid h-10 w-10 place-items-center rounded-xl bg-mint text-ink"><Icon size={20} aria-hidden="true" /></span>
            {label}
          </Link>
        ))}
      </div>

      {recent.length > 0 && (
        <section className="mt-7" aria-label="Recent exams">
          <div className="flex items-center justify-between">
            <h2 className="text-xs font-black uppercase tracking-widest text-slate-500">Recent exams</h2>
            <Link to="/results" className="text-sm font-bold text-brand">See all</Link>
          </div>
          <ul className="mt-3 grid gap-2">
            {recent.map((e) => (
              <li key={e.id}>
                <Link to={`/results/${e.id}`} className="flex items-center justify-between rounded-2xl border border-slate-200 bg-white px-4 py-3">
                  <span className="font-bold text-ink">{subjectName(subjects, e.subject)}</span>
                  <span className="flex items-center gap-1 text-sm font-semibold text-slate-600">{e.score}/{e.total} · {e.percentage}% <ChevronRight size={16} aria-hidden="true" /></span>
                </Link>
              </li>
            ))}
          </ul>
        </section>
      )}
      <p className="mt-8 text-xs text-slate-400">Early build. Practice questions are original and still being proof-read, so report anything that looks wrong.</p>
    </main>
  )
}
