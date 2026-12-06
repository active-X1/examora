import { ChevronRight } from 'lucide-react'
import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../../lib/api'
import { subjectName, useSubjects } from '../../lib/useSubjects'
import type { History } from '../../types/api'

const when = (iso: string) => new Date(iso).toLocaleDateString(undefined, { day: 'numeric', month: 'short', year: 'numeric' })

export default function ResultsPage() {
  const [history, setHistory] = useState<History | null>(null)
  const [failed, setFailed] = useState(false)
  const subjects = useSubjects()

  useEffect(() => {
    api<History>('/history/').then(setHistory).catch(() => setFailed(true))
  }, [])

  return (
    <main className="mx-auto max-w-md px-5 pb-10 pt-5">
      <h1 className="text-2xl font-black text-ink">Results</h1>
      <p className="text-slate-600">Your exams and practice, newest first.</p>
      {failed && <p role="alert" className="mt-4 rounded-xl bg-red-50 px-3 py-2 text-sm font-semibold text-red-700">Could not load your results. Check your connection.</p>}
      {!history && !failed && <p className="mt-6 text-slate-600">Loading…</p>}
      {history && history.exams.length === 0 && history.practice.length === 0 && (
        <div className="mt-6 rounded-3xl border border-dashed border-slate-300 p-6 text-center">
          <p className="font-bold text-ink">Nothing here yet</p>
          <p className="mt-1 text-sm text-slate-600">Finish an exam or a practice session and it will show up here.</p>
          <Link to="/study/exam" className="mt-4 inline-block rounded-xl bg-brand px-5 py-3 font-bold text-white">Take an exam</Link>
        </div>
      )}
      {history && history.exams.length > 0 && (
        <section className="mt-6" aria-label="Exams">
          <h2 className="text-xs font-black uppercase tracking-widest text-slate-500">Exams</h2>
          <ul className="mt-3 grid gap-2">
            {history.exams.map((e) => (
              <li key={e.id}>
                <Link to={`/results/${e.id}`} className="block rounded-2xl border border-slate-200 bg-white px-4 py-3">
                  <span className="flex items-center justify-between">
                    <span className="font-bold text-ink">{subjectName(subjects, e.subject)}</span>
                    <span className="flex items-center gap-1 text-sm font-semibold text-slate-600">{e.score}/{e.total} <ChevronRight size={16} aria-hidden="true" /></span>
                  </span>
                  <span className="mt-2 block h-2 overflow-hidden rounded-full bg-slate-100"><span className="block h-full rounded-full bg-brand" style={{ width: `${Math.min(100, Number(e.percentage))}%` }} /></span>
                  <span className="mt-1 block text-xs text-slate-500">{e.percentage}% · {when(e.submitted_at)}</span>
                </Link>
              </li>
            ))}
          </ul>
        </section>
      )}
      {history && history.practice.length > 0 && (
        <section className="mt-6" aria-label="Practice">
          <h2 className="text-xs font-black uppercase tracking-widest text-slate-500">Practice</h2>
          <ul className="mt-3 grid gap-2">
            {history.practice.map((p) => (
              <li key={p.id}>
                <Link to={`/practice/${p.id}`} className="flex items-center justify-between rounded-2xl border border-slate-200 bg-white px-4 py-3">
                  <span>
                    <span className="block font-bold text-ink">{subjectName(subjects, p.subject)}</span>
                    <span className="text-xs text-slate-500">{when(p.started_at)} · {p.status === 'completed' ? 'finished' : 'in progress'}</span>
                  </span>
                  <span className="flex items-center gap-1 text-sm font-semibold text-slate-600">{p.correct}/{p.answered} right <ChevronRight size={16} aria-hidden="true" /></span>
                </Link>
              </li>
            ))}
          </ul>
        </section>
      )}
    </main>
  )
}
