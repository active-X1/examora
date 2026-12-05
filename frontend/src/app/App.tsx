import { GraduationCap } from 'lucide-react'
import { Link, Navigate, Route, Routes } from 'react-router-dom'
import type { ReactNode } from 'react'
import AiTutorPage from '../features/ai/AiTutorPage'
import { AuthProvider } from '../features/auth/AuthProvider'
import { useAuth } from '../features/auth/AuthContext'
import AuthPage from '../features/auth/AuthPage'
import { ForgotPasswordPage, ResetPasswordPage } from '../features/auth/ResetPages'
import ExamPage from '../features/exam/ExamPage'
import ResultPage from '../features/exam/ResultPage'
import PracticeSessionPage from '../features/practice/PracticeSessionPage'
import PracticeSetupPage from '../features/practice/PracticeSetupPage'

function Header() {
  const { user, logout } = useAuth()
  return (
    <header className="border-b border-slate-200 bg-white">
      <div className="mx-auto flex max-w-3xl items-center justify-between px-5 py-3">
        <Link to="/" className="flex items-center gap-2 font-black text-ink" aria-label="EXAMORA home">
          <span className="grid h-9 w-9 place-items-center rounded-xl bg-ink text-mint"><GraduationCap size={20} /></span>
          EXAMORA<span className="text-brand">.</span>
        </Link>
        {user && (
          <div className="flex items-center gap-4">
            <Link to="/ai" className="text-sm font-bold text-brand">AI tutor</Link>
            <button onClick={() => void logout()} className="text-sm font-bold text-slate-600 underline">Sign out</button>
          </div>
        )}
      </div>
    </header>
  )
}

function RequireAuth({ children }: { children: ReactNode }) {
  const { user, loading } = useAuth()
  if (loading) return <p className="p-5 text-slate-600">Loading…</p>
  return user ? <>{children}</> : <Navigate to="/login" replace />
}

function Home() {
  const { user } = useAuth()
  return (
    <main className="mx-auto max-w-2xl px-5 py-14">
      <h1 className="text-4xl font-black tracking-tight text-ink">Prepare. Practise. Perform.</h1>
      <p className="mt-4 text-lg leading-8 text-slate-600">Practise with reviewed questions and learn from clear explanations.</p>
      <div className="mt-8 flex gap-3">
        {user
          ? <><Link to="/practice" className="rounded-xl bg-brand px-5 py-3 font-bold text-white">Start practising</Link>
              <Link to="/ai" className="rounded-xl border border-slate-300 px-5 py-3 font-bold text-ink">Ask the AI tutor</Link></>
          : <><Link to="/register" className="rounded-xl bg-brand px-5 py-3 font-bold text-white">Get started</Link>
              <Link to="/login" className="rounded-xl border border-slate-300 px-5 py-3 font-bold text-ink">Sign in</Link></>}
      </div>
      <p className="mt-10 text-xs text-slate-400">Early build. Practice questions are original and still being proof-read, so report anything that looks wrong.</p>
    </main>
  )
}

export default function App() {
  return (
    <AuthProvider>
      <div className="min-h-screen bg-paper text-slate-900">
        <Header />
        <Routes>
          <Route path="/" element={<Home />} />
          <Route path="/login" element={<AuthPage mode="login" />} />
          <Route path="/forgot-password" element={<ForgotPasswordPage />} />
          <Route path="/reset-password" element={<ResetPasswordPage />} />
          <Route path="/register" element={<AuthPage mode="register" />} />
          <Route path="/practice" element={<RequireAuth><PracticeSetupPage /></RequireAuth>} />
          <Route path="/practice/:id" element={<RequireAuth><PracticeSessionPage /></RequireAuth>} />
          <Route path="/ai" element={<RequireAuth><AiTutorPage /></RequireAuth>} />
          <Route path="/exam/:id" element={<RequireAuth><ExamPage /></RequireAuth>} />
          <Route path="/results/:id" element={<RequireAuth><ResultPage /></RequireAuth>} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </div>
    </AuthProvider>
  )
}
