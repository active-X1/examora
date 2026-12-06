import { Atom, BookOpen, Calculator, ChevronRight, FlaskConical, GraduationCap, Leaf, TrendingUp } from 'lucide-react'
import type { LucideIcon } from 'lucide-react'
import { Link, Navigate, useParams } from 'react-router-dom'
import { useSubjects } from '../../lib/useSubjects'

const ICONS: Record<string, LucideIcon> = { MTH: Calculator, ENG: BookOpen, PHY: Atom, CHM: FlaskConical, BIO: Leaf, ECO: TrendingUp }
export const iconFor = (code: string): LucideIcon => ICONS[code] ?? GraduationCap

export default function SubjectsPage() {
  const { mode } = useParams()
  const subjects = useSubjects()
  if (mode !== 'exam' && mode !== 'practice') return <Navigate to="/" replace />

  return (
    <main className="mx-auto max-w-md px-5 pb-10 pt-5">
      <h1 className="text-2xl font-black text-ink">{mode === 'exam' ? 'Timed exam' : 'Practice'}</h1>
      <p className="text-slate-600">Choose a subject.</p>
      {subjects === null && <p className="mt-6 text-slate-600">Loading subjects…</p>}
      {subjects?.length === 0 && <p className="mt-6 text-slate-600">No subjects are available yet.</p>}
      <ul className="mt-5 grid gap-3">
        {subjects?.map((s) => {
          const Icon = iconFor(s.code)
          return (
            <li key={s.code}>
              <Link to={`/study/${mode}/${s.code}`} className="flex items-center gap-4 rounded-2xl border border-slate-200 bg-white p-4 shadow-sm active:bg-slate-50">
                <span className="grid h-11 w-11 place-items-center rounded-xl bg-mint text-ink"><Icon size={22} aria-hidden="true" /></span>
                <span className="flex-1 font-bold text-ink">{s.name}</span>
                <ChevronRight className="text-slate-400" size={20} aria-hidden="true" />
              </Link>
            </li>
          )
        })}
      </ul>
    </main>
  )
}
