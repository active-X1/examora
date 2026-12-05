import { useCallback, useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import AskAi from '../../components/AskAi'
import RenderBlocks from '../../components/RenderBlocks'
import { api, ApiRequestError } from '../../lib/api'
import type { Feedback, PracticeSession } from '../../types/api'

export default function PracticeSessionPage() {
  const { id } = useParams()
  const [session, setSession] = useState<PracticeSession | null>(null)
  const [index, setIndex] = useState(0)
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    api<PracticeSession>(`/practice/sessions/${id}/`)
      .then((s) => {
        setSession(s)
        const firstOpen = s.items.findIndex((i) => i.feedback === null)
        setIndex(firstOpen === -1 ? 0 : firstOpen)
      })
      .catch(() => setError('Could not load this session.'))
  }, [id])

  const answer = useCallback(async (questionId: string, optionId: string) => {
    setBusy(true)
    setError(null)
    try {
      const feedback = await api<Feedback>(`/practice/sessions/${id}/answers/`, {
        method: 'POST',
        body: { question_id: questionId, option_id: optionId },
      })
      setSession((s) => s && { ...s, items: s.items.map((it) => (it.question.id === questionId ? { ...it, feedback } : it)) })
    } catch (err) {
      setError(err instanceof ApiRequestError ? err.message : 'Could not save your answer. Try again.')
    } finally {
      setBusy(false)
    }
  }, [id])

  if (error && !session) return <main className="p-5"><p role="alert" className="text-red-700">{error}</p><Link to="/practice" className="underline">Back</Link></main>
  if (!session) return <main className="p-5 text-slate-600">Loading…</main>

  const item = session.items[index]
  const fb = item.feedback
  const answered = session.items.filter((i) => i.feedback).length
  const correct = session.items.filter((i) => i.feedback?.is_correct).length

  return (
    <main className="mx-auto max-w-2xl px-5 py-6">
      <p className="text-sm font-semibold text-slate-500" aria-live="polite">
        Question {index + 1} of {session.items.length} · {answered} answered · {correct} correct
      </p>
      <section className="mt-4 rounded-2xl border border-slate-200 bg-white p-5">
        <RenderBlocks blocks={item.question.stem} />
        <ul className="mt-5 grid gap-2" role="list">
          {item.question.options.map((o) => {
            const isSelected = fb?.selected_option_id === o.id
            const isCorrect = fb?.correct_option_id === o.id
            const tone = !fb ? 'border-slate-300 hover:border-brand' : isCorrect ? 'border-emerald-600 bg-emerald-50' : isSelected ? 'border-red-600 bg-red-50' : 'border-slate-200 opacity-70'
            return (
              <li key={o.id}>
                <button disabled={busy || fb !== null} onClick={() => answer(item.question.id, o.id)} className={`flex min-h-12 w-full items-start gap-3 rounded-xl border-2 px-4 py-3 text-left ${tone}`}>
                  <span className="font-black">{o.key}.</span>
                  <span className="flex-1"><RenderBlocks blocks={o.content} /></span>
                  {fb && isCorrect && <span className="text-xs font-bold text-emerald-700">Correct</span>}
                  {fb && isSelected && !isCorrect && <span className="text-xs font-bold text-red-700">Your answer</span>}
                </button>
              </li>
            )
          })}
        </ul>
        {fb && (
          <div className="mt-5 rounded-xl bg-slate-50 p-4" aria-live="polite">
            <p className="font-black">{fb.is_correct ? 'Well done — that is correct.' : `Not quite. The correct answer is ${fb.correct_option_key}.`}</p>
            <div className="mt-2 text-slate-700"><RenderBlocks blocks={fb.explanation} /></div>
            {!fb.is_correct && fb.option_explanations[item.question.options.find((o) => o.id === fb.selected_option_id)?.key ?? ''] && (
              <div className="mt-2 text-slate-700"><RenderBlocks blocks={fb.option_explanations[item.question.options.find((o) => o.id === fb.selected_option_id)!.key]} /></div>
            )}
          </div>
        )}
        {fb && <AskAi key={item.question.id} questionId={item.question.id} />}
        {error && <p role="alert" className="mt-3 text-sm font-semibold text-red-700">{error}</p>}
      </section>
      <nav className="mt-4 flex items-center justify-between" aria-label="Question navigation">
        <button onClick={() => setIndex((i) => Math.max(0, i - 1))} disabled={index === 0} className="rounded-xl border border-slate-300 px-4 py-3 font-bold disabled:opacity-40">Previous</button>
        {session.status === 'completed' && index === session.items.length - 1
          ? <Link to="/practice" className="rounded-xl bg-brand px-4 py-3 font-bold text-white">Finish · {correct}/{session.items.length}</Link>
          : <button onClick={() => setIndex((i) => Math.min(session.items.length - 1, i + 1))} disabled={index === session.items.length - 1} className="rounded-xl bg-brand px-4 py-3 font-bold text-white disabled:opacity-40">Next</button>}
      </nav>
    </main>
  )
}
