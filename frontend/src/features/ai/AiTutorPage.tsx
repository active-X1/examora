import AskAi from '../../components/AskAi'

export default function AiTutorPage() {
  return (
    <main className="mx-auto max-w-2xl px-5 py-6">
      <h1 className="text-2xl font-black text-ink">AI tutor</h1>
      <p className="mt-2 text-slate-600">Ask about any topic in Maths, Physics, Chemistry, Biology, English or Economics and get a step-by-step explanation. It is switched off while a timed exam is running.</p>
      <AskAi defaultOpen />
      <p className="mt-6 text-xs text-slate-400">AI can make mistakes. Check important answers with your textbook or teacher.</p>
    </main>
  )
}
