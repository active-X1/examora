import { useCallback, useEffect, useRef, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import RenderBlocks from '../../components/RenderBlocks'
import { api, ApiRequestError } from '../../lib/api'
import type { ExamSession } from '../../types/api'

const fmt = (s: number) => `${String(Math.floor(s / 60)).padStart(2, '0')}:${String(s % 60).padStart(2, '0')}`

export default function ExamPage() {
  const { id } = useParams()
  const navigate = useNavigate()
  const [exam, setExam] = useState<ExamSession | null>(null)
  const [index, setIndex] = useState(0)
  const [left, setLeft] = useState(0)
  const [unsaved, setUnsaved] = useState<Record<string, string>>({}) // questionId -> optionId awaiting retry
  const [error, setError] = useState<string | null>(null)
  const [confirming, setConfirming] = useState(false)
  const seq = useRef<Record<string, number>>({})
  const deadline = useRef(0) // local ms timestamp, derived from the SERVER clock

  const load = useCallback(async () => {
    const e = await api<ExamSession>(`/exams/sessions/${id}/`)
    if (e.status === 'submitted') { navigate(`/results/${e.id}`, { replace: true }); return }
    deadline.current = Date.now() + e.seconds_remaining * 1000
    e.items.forEach((it) => { seq.current[it.question.id] = it.seq })
    setExam(e)
  }, [id, navigate])

  useEffect(() => { load().catch(() => setError('Could not load this exam.')) }, [load])

  useEffect(() => {
    if (!exam) return
    const t = setInterval(() => {
      const remaining = Math.max(0, Math.round((deadline.current - Date.now()) / 1000))
      setLeft(remaining)
      if (remaining === 0) { clearInterval(t); load().catch(() => navigate(`/results/${exam.id}`)) } // server auto-submits
    }, 1000)
    return () => clearInterval(t)
  }, [exam, load, navigate])

  const send = useCallback(async (questionId: string, optionId: string) => {
    const next = (seq.current[questionId] ?? 0) + 1
    seq.current[questionId] = next
    try {
      await api(`/exams/sessions/${id}/answers/`, { method: 'PATCH', body: { question_id: questionId, option_id: optionId, seq: next } })
      setUnsaved((u) => { const rest = { ...u }; delete rest[questionId]; return rest })
    } catch (err) {
      if (err instanceof ApiRequestError && err.code === 'EXAM_EXPIRED') { void load(); return }
      setUnsaved((u) => ({ ...u, [questionId]: optionId }))
    }
  }, [id, load])

  const choose = (questionId: string, optionId: string) => {
    setExam((e) => e && { ...e, items: e.items.map((it) => (it.question.id === questionId ? { ...it, selected_option_id: optionId } : it)) })
    void send(questionId, optionId)
  }

  const toggleFlag = async (questionId: string, flagged: boolean) => {
    setExam((e) => e && { ...e, items: e.items.map((it) => (it.question.id === questionId ? { ...it, flagged } : it)) })
    try { await api(`/exams/sessions/${id}/flag/`, { method: 'POST', body: { question_id: questionId, flagged } }) } catch { setError('Could not save the flag.') }
  }

  const submit = async () => {
    try {
      await Promise.all(Object.entries(unsaved).map(([q, o]) => send(q, o))) // last attempt to save pending answers
      await api(`/exams/sessions/${id}/submit/`, { method: 'POST' })
      navigate(`/results/${id}`)
    } catch { setError('Could not submit. Check your connection and try again.') }
  }

  if (error && !exam) return <main className="p-5"><p role="alert" className="text-red-700">{error}</p><Link to="/practice" className="underline">Back</Link></main>
  if (!exam) return <main className="p-5 text-slate-600">Loading…</main>
  const item = exam.items[index]
  const answered = exam.items.filter((i) => i.selected_option_id).length
  const low = left <= 60

  return (
    <main className="mx-auto max-w-3xl px-5 py-4">
      <div className="sticky top-0 z-10 flex items-center justify-between rounded-xl bg-white/95 py-2 backdrop-blur">
        <p className="text-sm font-semibold text-slate-600">{answered}/{exam.items.length} answered</p>
        <p role="timer" aria-label="Time remaining" className={`font-mono text-xl font-black ${low ? 'text-red-600' : 'text-ink'}`}>{fmt(left)}</p>
      </div>
      <section className="mt-3 rounded-2xl border border-slate-200 bg-white p-5">
        <div className="flex items-start justify-between gap-3">
          <p className="text-sm font-bold text-slate-500">Question {index + 1}</p>
          <button onClick={() => void toggleFlag(item.question.id, !item.flagged)} aria-pressed={item.flagged} className={`rounded-lg border px-3 py-1 text-sm font-bold ${item.flagged ? 'border-amber-500 bg-amber-50 text-amber-700' : 'border-slate-300'}`}>{item.flagged ? 'Flagged' : 'Flag for review'}</button>
        </div>
        <div className="mt-2"><RenderBlocks blocks={item.question.stem} /></div>
        <ul className="mt-4 grid gap-2" role="list">
          {item.question.options.map((o) => (
            <li key={o.id}>
              <button onClick={() => choose(item.question.id, o.id)} aria-pressed={item.selected_option_id === o.id} className={`flex min-h-12 w-full items-start gap-3 rounded-xl border-2 px-4 py-3 text-left ${item.selected_option_id === o.id ? 'border-brand bg-brand/10' : 'border-slate-300'}`}>
                <span className="font-black">{o.key}.</span><span className="flex-1"><RenderBlocks blocks={o.content} /></span>
              </button>
            </li>
          ))}
        </ul>
        {unsaved[item.question.id] && <p role="alert" className="mt-3 text-sm font-semibold text-amber-700">Not saved yet. <button className="underline" onClick={() => void send(item.question.id, unsaved[item.question.id])}>Retry</button></p>}
      </section>
      <nav className="mt-3 flex flex-wrap gap-2" aria-label="Question palette">
        {exam.items.map((it, i) => (
          <button key={it.question.id} onClick={() => setIndex(i)} aria-label={`Question ${i + 1}${it.selected_option_id ? ', answered' : ''}${it.flagged ? ', flagged' : ''}`} aria-current={i === index} className={`h-10 w-10 rounded-lg border-2 text-sm font-bold ${i === index ? 'border-ink' : 'border-slate-300'} ${it.flagged ? 'bg-amber-100' : it.selected_option_id ? 'bg-brand/15' : 'bg-white'}`}>{i + 1}</button>
        ))}
      </nav>
      <div className="mt-4 flex items-center justify-between">
        <button onClick={() => setIndex((i) => Math.max(0, i - 1))} disabled={index === 0} className="rounded-xl border border-slate-300 px-4 py-3 font-bold disabled:opacity-40">Previous</button>
        {index < exam.items.length - 1
          ? <button onClick={() => setIndex((i) => i + 1)} className="rounded-xl bg-brand px-4 py-3 font-bold text-white">Next</button>
          : <button onClick={() => setConfirming(true)} className="rounded-xl bg-ink px-4 py-3 font-bold text-white">Submit exam</button>}
      </div>
      {error && <p role="alert" className="mt-3 text-sm font-semibold text-red-700">{error}</p>}
      {confirming && (
        <div role="dialog" aria-modal="true" aria-label="Confirm submission" className="fixed inset-0 grid place-items-center bg-black/40 p-5">
          <div className="max-w-sm rounded-2xl bg-white p-5">
            <p className="font-black">Submit your exam?</p>
            <p className="mt-2 text-slate-600">{exam.items.length - answered > 0 ? `${exam.items.length - answered} question(s) are unanswered. ` : ''}You cannot change answers after submitting.</p>
            <div className="mt-4 flex justify-end gap-2">
              <button onClick={() => setConfirming(false)} className="rounded-xl border border-slate-300 px-4 py-2 font-bold">Keep working</button>
              <button onClick={() => void submit()} className="rounded-xl bg-brand px-4 py-2 font-bold text-white">Submit</button>
            </div>
          </div>
        </div>
      )}
    </main>
  )
}
