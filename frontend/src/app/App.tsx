import { ChevronLeft, GraduationCap } from 'lucide-react'
import { Link, Navigate, Route, Routes, useLocation, useNavigate } from 'react-router-dom'
import type { ReactNode } from 'react'
import Toaster from '../components/Toaster'
import { useNativeBack } from '../lib/useNativeBack'
import AiTutorPage from '../features/ai/AiTutorPage'
import { AuthProvider } from '../features/auth/AuthProvider'
import { useAuth } from '../features/auth/AuthContext'
import AuthPage from '../features/auth/AuthPage'
import { ForgotPasswordPage, ResetPasswordPage } from '../features/auth/ResetPages'
import VerifyEmailPage from '../features/auth/VerifyEmailPage'
import ExamPage from '../features/exam/ExamPage'
import ResultPage from '../features/exam/ResultPage'
import HomePage from '../features/home/HomePage'
import PracticeSessionPage from '../features/practice/PracticeSessionPage'
import { PrivacyPage, TermsPage } from '../features/profile/LegalPages'
import ProfilePage from '../features/profile/ProfilePage'
import ResultsPage from '../features/results/ResultsPage'
import StudySetupPage from '../features/study/StudySetupPage'
import SubjectsPage from '../features/study/SubjectsPage'
import TipsPage from '../features/tips/TipsPage'
import WelcomePage, { hasSeenWelcome } from '../features/welcome/WelcomePage'

function Header() {
  const { user } = useAuth()
  const { pathname } = useLocation()
  const navigate = useNavigate()
  if (pathname === '/welcome') return null
  const canGoBack = pathname !== '/' && pathname !== '/login'
  const initial = (user?.display_name || user?.email || '?')[0].toUpperCase()
  return (
    <header className="sticky top-0 z-40 border-b border-slate-200 bg-white/95 backdrop-blur">
      <div className="mx-auto flex max-w-3xl items-center justify-between px-3 py-2.5">
        <div className="flex items-center gap-1">
          {canGoBack && (
            <button onClick={() => (window.history.length > 1 ? navigate(-1) : navigate('/', { replace: true }))} aria-label="Back" className="grid h-10 w-10 place-items-center rounded-xl text-ink">
              <ChevronLeft size={24} />
            </button>
          )}
          <Link to="/" className="flex items-center gap-2 font-black text-ink" aria-label="EXAMORA home">
            <span className="grid h-9 w-9 place-items-center rounded-xl bg-ink text-mint"><GraduationCap size={20} /></span>
            EXAMORA<span className="text-brand">.</span>
          </Link>
        </div>
        {user && (
          <Link to="/profile" aria-label="Your profile" className="grid h-10 w-10 place-items-center rounded-full bg-brand text-base font-black text-white">{initial}</Link>
        )}
      </div>
    </header>
  )
}

function Loading() {
  return <p className="p-5 text-slate-600">Loading…</p>
}

function RequireAuth({ children }: { children: ReactNode }) {
  const { user, loading } = useAuth()
  if (loading) return <Loading />
  return user ? <>{children}</> : <Navigate to="/login" replace />
}

function Root() {
  const { user, loading } = useAuth()
  if (loading) return <Loading />
  if (user) return <HomePage />
  return <Navigate to={hasSeenWelcome() ? '/login' : '/welcome'} replace />
}

function Shell() {
  useNativeBack()
  const guard = (page: ReactNode) => <RequireAuth>{page}</RequireAuth>
  return (
    <div className="min-h-screen bg-paper text-slate-900">
      <Header />
      <Routes>
        <Route path="/" element={<Root />} />
        <Route path="/welcome" element={<WelcomePage />} />
        <Route path="/login" element={<AuthPage mode="login" />} />
        <Route path="/register" element={<AuthPage mode="register" />} />
        <Route path="/verify" element={<VerifyEmailPage />} />
        <Route path="/forgot-password" element={<ForgotPasswordPage />} />
        <Route path="/reset-password" element={<ResetPasswordPage />} />
        <Route path="/privacy" element={<PrivacyPage />} />
        <Route path="/terms" element={<TermsPage />} />
        <Route path="/study/:mode" element={guard(<SubjectsPage />)} />
        <Route path="/study/:mode/:subject" element={guard(<StudySetupPage />)} />
        <Route path="/practice" element={<Navigate to="/study/practice" replace />} />
        <Route path="/practice/:id" element={guard(<PracticeSessionPage />)} />
        <Route path="/exam/:id" element={guard(<ExamPage />)} />
        <Route path="/results" element={guard(<ResultsPage />)} />
        <Route path="/results/:id" element={guard(<ResultPage />)} />
        <Route path="/tips" element={guard(<TipsPage />)} />
        <Route path="/ai" element={guard(<AiTutorPage />)} />
        <Route path="/profile" element={guard(<ProfilePage />)} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
      <Toaster />
    </div>
  )
}

export default function App() {
  return (
    <AuthProvider>
      <Shell />
    </AuthProvider>
  )
}
