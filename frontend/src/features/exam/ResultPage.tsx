import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import AskAi from '../../components/AskAi'
import RenderBlocks from '../../components/RenderBlocks'
import { api } from '../../lib/api'
import type { ExamResult, ExamSession, ReviewItem } from '../../types/api'

export default function ResultPage() {
  const { id } = useParams()
  const [result, setResult] = useState<ExamResult | null>(null)
  const [review, setReview] = useState<ReviewItem[]>([])
  const [exam, setExam] = useState<ExamSession | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [saved, setSaved] = useState<Set<string>>(new Set())

  useEffect(() => {
    Promise.all([
      api<ExamResult>(`/results/${id}/`),
      api<ReviewItem[]>(`/results/${id}/review/`),
      api<ExamSession>(`/exams/sessions/${id}/`),
    ])
      .then(([r, rv, e]) => { setResult(r); setReview(rv); setExam(e) })
      .catch(() => setError('Results are not available yet.'))
  }, [id])

  const bookmark = (questionId: string) =>
    api('/bookmarks/', { method: 'POST', body: { question_id: questionId } })
      .then(() => setSaved((s) => new Set(s).add(questionId)))
      .catch(() => setError('Could not save the bookmark.'))

  if (error && !result) return <main className="p-5"><p role="alert" className="text-red-700">{error}</p><Link to="/practice" className="underline">Back</Link></main>
  if (!result || !exam) return <main className="p-5 text-slate-600">Loading…</main>
  const label = { correct: 'Correct', wrong: 'Wrong', unanswered: 'Unanswered' } as const

  return (
    <main className="mx-auto max-w-3xl px-5 py-6">
      <h1 className="text-2xl font-black text-ink">Your result</h1>
      <p className="mt-2 text-4xl font-black text-brand">{result.score}/{result.total} <span className="text-lg text-slate-500">({result.percentage}%)</span></p>
      {result.auto_submitted && <p className="mt-1 text-sm text-slate-600">Time ran out, so your saved answers were submitted automatically.</p>}
      <ol className="mt-6 grid gap-3">
        {review.map((r) => {
          const q = exam.items.find((i) => i.question.id === r.question_id)?.question
          if (!q) return null
          return (
            <li key={r.question_id} className="rounded-2xl border border-slate-200 bg-white p-4">
              <p className="text-sm font-bold text-slate-500">Question {r.position} · {label[r.status]}{r.flagged ? ' · flagged' : ''}</p>
              <div className="mt-1"><RenderBlocks blocks={q.stem} /></div>
              <p className="mt-2 text-sm">Correct answer: <strong>{r.correct_option_key}</strong>{r.selected_option_id && r.status === 'wrong' ? <> · You chose <strong>{q.options.find((o) => o.id === r.selected_option_id)?.key}</strong></> : null}</p>
              <div className="mt-2 text-sm text-slate-700"><RenderBlocks blocks={r.explanation} /></div>
              <button onClick={() => void bookmark(r.question_id)} disabled={saved.has(r.question_id)} className="mt-2 text-sm font-bold text-brand underline disabled:no-underline disabled:text-slate-500">{saved.has(r.question_id) ? 'Bookmarked' : 'Bookmark'}</button>
              <AskAi questionId={r.question_id} />
            </li>
          )
        })}
      </ol>
      {error && <p role="alert" className="mt-4 text-sm font-semibold text-red-700">{error}</p>}
      <Link to="/practice" className="mt-6 inline-block rounded-xl bg-brand px-5 py-3 font-bold text-white">Practise again</Link>
    </main>
  )
}
