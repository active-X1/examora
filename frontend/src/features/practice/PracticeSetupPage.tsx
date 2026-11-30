import { useEffect, useState } from 'react'
import type { FormEvent } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { api, ApiRequestError } from '../../lib/api'
import type { ExamSession, History, PracticeSession, Subject } from '../../types/api'

export default function PracticeSetupPage() {
  const navigate = useNavigate()
  const [subjects, setSubjects] = useState<Subject[] | null>(null)
  const [subject, setSubject] = useState('')
  const [count, setCount] = useState(10)
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)
  const [history, setHistory] = useState<History | null>(null)

  useEffect(() => {
    api<Subject[]>('/subjects/?examination=JAMB')
      .then((rows) => {
        setSubjects(rows)
        if (rows[0]) setSubject(rows[0].code)
      })
      .catch(() => setError('Could not load subjects.'))
  }, [])

  useEffect(() => {
    api<History>('/history/').then(setHistory).catch(() => setHistory(null))
  }, [])

  async function onStart(e: FormEvent, timed = false) {
    e.preventDefault()
    setBusy(true)
    setError(null)
    try {
      if (timed) {
        const exam = await api<ExamSession>('/exams/sessions/', { method: 'POST', body: { examination: 'JAMB', subject, count } })
        navigate(`/exam/${exam.id}`)
        return
      }
      const session = await api<PracticeSession>('/practice/sessions/', {
        method: 'POST',
        body: { examination: 'JAMB', subject, count },
      })
      navigate(`/practice/${session.id}`)
    } catch (err) {
      if (err instanceof ApiRequestError && err.code === 'PRO_REQUIRED') setError('These questions are available with Pro.')
      else if (err instanceof ApiRequestError && err.code === 'ALLOWANCE_EXHAUSTED') setError('Your free allowance for this selection is used up.')
      else setError(err instanceof ApiRequestError ? err.message : 'Something went wrong.')
    } finally {
      setBusy(false)
    }
  }

  return (
    <main className="mx-auto max-w-md px-5 py-8">
      <h1 className="text-2xl font-black text-ink">Practice</h1>
      {subjects === null && !error && <p className="mt-4 text-slate-600">Loading subjects…</p>}
      {subjects?.length === 0 && <p className="mt-4 text-slate-600">No subjects are available yet.</p>}
      {subjects && subjects.length > 0 && (
        <form onSubmit={onStart} className="mt-6 grid gap-4">
          <label className="text-sm font-semibold text-slate-700">Subject
            <select className="mt-1 w-full rounded-xl border border-slate-300 bg-white px-3 py-3 text-base" value={subject} onChange={(e) => setSubject(e.target.value)}>
              {subjects.map((s) => <option key={s.code} value={s.code}>{s.name}</option>)}
            </select>
          </label>
          <label className="text-sm font-semibold text-slate-700">Number of questions
            <input type="number" min={1} max={20} value={count} onChange={(e) => setCount(Math.min(20, Math.max(1, Number(e.target.value) || 1)))} className="mt-1 w-full rounded-xl border border-slate-300 px-3 py-3 text-base" />
          </label>
          <button disabled={busy} className="rounded-xl bg-brand px-5 py-3 text-base font-bold text-white disabled:opacity-60">{busy ? 'Starting…' : 'Start practice'}</button>
          <button type="button" disabled={busy} onClick={(e) => void onStart(e, true)} className="rounded-xl border-2 border-ink px-5 py-3 text-base font-bold text-ink disabled:opacity-60">Start timed exam</button>
        </form>
      )}
      {history && history.exams.length > 0 && (
        <section className="mt-8" aria-label="Recent exams">
          <h2 className="font-black text-ink">Recent exams</h2>
          <ul className="mt-2 grid gap-2">
            {history.exams.slice(0, 5).map((e) => (
              <li key={e.id}><Link to={`/results/${e.id}`} className="flex justify-between rounded-xl border border-slate-200 bg-white px-4 py-3 text-sm font-semibold">
                <span>{e.subject}</span><span>{e.score}/{e.total} ({e.percentage}%)</span></Link></li>
            ))}
          </ul>
        </section>
      )}
      {error && <p role="alert" className="mt-4 rounded-xl bg-red-50 px-3 py-2 text-sm font-semibold text-red-700">{error}</p>}
    </main>
  )
}
