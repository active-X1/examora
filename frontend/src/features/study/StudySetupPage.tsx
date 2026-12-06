import { useEffect, useState } from 'react'
import { Navigate, useNavigate, useParams } from 'react-router-dom'
import { api, ApiRequestError } from '../../lib/api'
import { subjectName, useSubjects } from '../../lib/useSubjects'
import type { ExamSession, PracticeSession } from '../../types/api'

interface Topic { slug: string; name: string; count: number }

const COUNTS = { practice: [5, 10, 15, 20], exam: [10, 20, 30, 40] } as const

export default function StudySetupPage() {
  const { mode, subject } = useParams()
  const navigate = useNavigate()
  const subjects = useSubjects()
  const [topics, setTopics] = useState<Topic[] | null>(null)
  const [topic, setTopic] = useState('')
  const [count, setCount] = useState<number>(10)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    if (!subject) return
    api<Topic[]>(`/topics/?subject=${encodeURIComponent(subject)}`).then(setTopics).catch(() => setTopics([]))
  }, [subject])

  if ((mode !== 'exam' && mode !== 'practice') || !subject) return <Navigate to="/" replace />

  const available = topics === null ? null : topic ? (topics.find((t) => t.slug === topic)?.count ?? 0) : topics.reduce((sum, t) => sum + t.count, 0)
  const options = COUNTS[mode]

  async function start() {
    setBusy(true)
    setError(null)
    const body = { examination: 'JAMB', subject, count, ...(topic ? { topic } : {}) }
    try {
      if (mode === 'exam') {
        const exam = await api<ExamSession>('/exams/sessions/', { method: 'POST', body })
        navigate(`/exam/${exam.id}`)
      } else {
        const session = await api<PracticeSession>('/practice/sessions/', { method: 'POST', body })
        navigate(`/practice/${session.id}`)
      }
    } catch (err) {
      if (err instanceof ApiRequestError && err.code === 'NO_QUESTIONS') setError('There are no questions for that selection yet. Try another topic.')
      else setError(err instanceof ApiRequestError ? err.message : 'Something went wrong. Check your connection and try again.')
    } finally {
      setBusy(false)
    }
  }

  const chip = (active: boolean, disabled = false) =>
    `rounded-xl border px-4 py-2.5 text-sm font-bold ${active ? 'border-brand bg-brand text-white' : 'border-slate-300 bg-white text-ink'} ${disabled ? 'opacity-40' : ''}`

  return (
    <main className="mx-auto max-w-md px-5 pb-10 pt-5">
      <h1 className="text-2xl font-black text-ink">{subjectName(subjects, subject)}</h1>
      <p className="text-slate-600">{mode === 'exam' ? 'Set up your timed exam.' : 'Set up your practice.'}</p>

      <h2 className="mt-6 text-xs font-black uppercase tracking-widest text-slate-500">Questions</h2>
      <div className="mt-3 flex flex-wrap gap-2">
        {options.map((n) => (
          <button key={n} type="button" aria-pressed={count === n} disabled={available !== null && available < n && n !== options[0]} onClick={() => setCount(n)} className={chip(count === n, available !== null && available < n && n !== options[0])}>{n}</button>
        ))}
      </div>
      {available !== null && <p className="mt-2 text-sm text-slate-500">{available} question{available === 1 ? '' : 's'} available{count > available && available > 0 ? `, so you will get ${available}` : ''}.</p>}

      <h2 className="mt-6 text-xs font-black uppercase tracking-widest text-slate-500">Focus on a topic</h2>
      <div className="mt-3 flex flex-wrap gap-2">
        <button type="button" aria-pressed={topic === ''} onClick={() => setTopic('')} className={chip(topic === '')}>All topics</button>
        {topics?.map((t) => (
          <button key={t.slug} type="button" aria-pressed={topic === t.slug} onClick={() => setTopic(t.slug)} className={chip(topic === t.slug)}>{t.name} <span className="opacity-70">({t.count})</span></button>
        ))}
      </div>

      {mode === 'exam' && <p className="mt-6 rounded-2xl bg-mint/40 px-4 py-3 text-sm text-ink">The time limit is set for you from the number of questions. The AI tutor is switched off until you submit.</p>}
      {error && <p role="alert" className="mt-4 rounded-xl bg-red-50 px-3 py-2 text-sm font-semibold text-red-700">{error}</p>}
      <button onClick={() => void start()} disabled={busy || available === 0} className="mt-6 w-full rounded-2xl bg-brand px-5 py-4 text-base font-bold text-white disabled:opacity-60">
        {busy ? 'Starting…' : mode === 'exam' ? 'Start exam' : 'Start practice'}
      </button>
    </main>
  )
}
