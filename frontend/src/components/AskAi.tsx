import { Sparkles } from 'lucide-react'
import { useState } from 'react'
import { api, ApiRequestError } from '../lib/api'

type Msg = { role: 'user' | 'assistant'; content: string }

/**
 * AI tutor chat. With a questionId it explains that question (the server only allows this after the student
 * has answered it, and never during a timed exam). Without one it is a general study chat.
 */
export default function AskAi({ questionId, defaultOpen = false }: { questionId?: string; defaultOpen?: boolean }) {
  const [open, setOpen] = useState(defaultOpen)
  const [text, setText] = useState('')
  const [messages, setMessages] = useState<Msg[]>([])
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)

  async function send(message: string) {
    const clean = message.trim()
    if (!clean || busy) return
    setBusy(true)
    setError(null)
    try {
      const r = await api<{ reply: string }>('/ai/ask/', {
        method: 'POST',
        body: { message: clean, question_id: questionId, history: messages.slice(-8) },
      })
      setMessages([...messages, { role: 'user', content: clean }, { role: 'assistant', content: r.reply }])
      setText('')
    } catch (err) {
      setError(err instanceof ApiRequestError ? err.message : 'Could not reach the AI tutor. Check your connection.')
    } finally {
      setBusy(false)
    }
  }

  if (!open) {
    return (
      <button onClick={() => setOpen(true)} className="mt-3 inline-flex items-center gap-2 rounded-xl border border-brand px-3 py-2 text-sm font-bold text-brand">
        <Sparkles size={16} aria-hidden="true" /> Ask AI tutor
      </button>
    )
  }

  return (
    <section className="mt-3 rounded-xl border border-slate-200 bg-slate-50 p-3" aria-label="AI tutor">
      <p className="flex items-center gap-2 text-sm font-black text-ink"><Sparkles size={16} aria-hidden="true" /> AI tutor</p>
      <div className="mt-2 grid gap-2" aria-live="polite">
        {messages.map((m, i) => (
          <p key={i} className={`whitespace-pre-wrap rounded-xl px-3 py-2 text-sm ${m.role === 'user' ? 'ml-8 bg-white text-slate-800' : 'mr-4 bg-emerald-50 text-slate-800'}`}>{m.content}</p>
        ))}
        {busy && <p className="text-sm text-slate-500">Thinking…</p>}
      </div>
      {questionId && messages.length === 0 && (
        <button disabled={busy} onClick={() => void send('Explain this question step by step, and why my answer was right or wrong.')} className="mt-2 rounded-lg bg-white px-3 py-2 text-sm font-bold text-brand underline">
          Explain this question
        </button>
      )}
      {error && <p role="alert" className="mt-2 text-sm font-semibold text-red-700">{error}</p>}
      <form className="mt-2 flex gap-2" onSubmit={(e) => { e.preventDefault(); void send(text) }}>
        <input value={text} onChange={(e) => setText(e.target.value)} maxLength={1000} placeholder="Ask a question…" aria-label="Your question" className="min-w-0 flex-1 rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm" />
        <button disabled={busy || !text.trim()} className="rounded-xl bg-brand px-4 py-2 text-sm font-bold text-white disabled:opacity-50">Send</button>
      </form>
    </section>
  )
}
