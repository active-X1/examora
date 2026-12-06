import { BarChart3, GraduationCap, Sparkles, Timer } from 'lucide-react'
import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'

const KEY = 'examora.welcomed'
export const hasSeenWelcome = () => {
  try { return localStorage.getItem(KEY) === '1' } catch { return false }
}

const SLIDES = [
  { icon: Timer, title: 'Practise like exam day', text: 'Timed CBT-style exams and relaxed practice, one subject at a time, so the real thing feels familiar.' },
  { icon: Sparkles, title: 'Understand every answer', text: 'Read clear explanations, then ask the AI tutor to teach it again, step by step, until it clicks.' },
  { icon: BarChart3, title: 'Watch yourself improve', text: 'Your scores and history are saved, so you always know what to revise next.' },
]

export default function WelcomePage() {
  const navigate = useNavigate()
  const [i, setI] = useState(0)
  const slide = SLIDES[i]
  const Icon = slide.icon
  const last = i === SLIDES.length - 1

  function finish(to: string) {
    try { localStorage.setItem(KEY, '1') } catch { /* storage unavailable: the intro will just show again */ }
    navigate(to, { replace: true })
  }

  return (
    <main className="mx-auto flex min-h-[calc(100vh-64px)] max-w-md flex-col px-6 pb-8 pt-4">
      <div className="flex justify-end">
        {!last && <button onClick={() => finish('/register')} className="rounded-lg px-3 py-2 text-sm font-bold text-slate-500">Skip</button>}
      </div>
      <div className="flex flex-1 flex-col items-center justify-center text-center">
        <span className="grid h-24 w-24 place-items-center rounded-3xl bg-ink text-mint shadow-soft"><Icon size={44} aria-hidden="true" /></span>
        <p className="mt-8 flex items-center gap-2 text-sm font-black uppercase tracking-widest text-brand"><GraduationCap size={16} aria-hidden="true" /> EXAMORA</p>
        <h1 className="mt-3 text-3xl font-black text-ink">{slide.title}</h1>
        <p className="mt-3 max-w-xs leading-7 text-slate-600">{slide.text}</p>
        <div className="mt-8 flex gap-2" aria-hidden="true">
          {SLIDES.map((_, n) => <span key={n} className={`h-2 rounded-full transition-all ${n === i ? 'w-8 bg-brand' : 'w-2 bg-slate-300'}`} />)}
        </div>
      </div>
      <button onClick={() => (last ? finish('/register') : setI(i + 1))} className="rounded-2xl bg-brand px-5 py-4 text-base font-bold text-white">
        {last ? 'Get started' : 'Next'}
      </button>
      <p className="mt-4 text-center text-sm text-slate-600">
        Already have an account? <Link to="/login" onClick={() => { try { localStorage.setItem(KEY, '1') } catch { /* see above */ } }} className="font-bold text-brand underline">Sign in</Link>
      </p>
    </main>
  )
}
