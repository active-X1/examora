import type { ReactNode } from 'react'

function Page({ title, children }: { title: string; children: ReactNode }) {
  return (
    <main className="mx-auto max-w-md px-5 pb-10 pt-5">
      <h1 className="text-2xl font-black text-ink">{title}</h1>
      <p className="mt-2 rounded-xl bg-amber-50 px-3 py-2 text-sm text-amber-900">Draft text for the early build. It should be reviewed before a public launch.</p>
      <div className="mt-4 grid gap-4 leading-7 text-slate-700">{children}</div>
    </main>
  )
}

const H = ({ children }: { children: ReactNode }) => <h2 className="mt-2 font-black text-ink">{children}</h2>

export function PrivacyPage() {
  return (
    <Page title="Privacy policy">
      <H>What we collect</H>
      <p>Your email address, your name if you give one, and your study activity: the questions you answer, your scores and your exam and practice history.</p>
      <H>The AI tutor</H>
      <p>When you use the AI tutor, the messages you type, and the text of the question you ask about, are sent to an AI service to produce a reply. Do not type private information such as passwords or phone numbers.</p>
      <H>How we use it</H>
      <p>To run your account, save your progress and improve the questions. We do not show adverts and we do not sell your data.</p>
      <H>On your phone</H>
      <p>Your sign-in token and your exam date are stored on your device. Signing out removes the token.</p>
      <H>Your choices</H>
      <p>You can change your name in your profile. To have your account and data deleted, contact us and we will remove them.</p>
    </Page>
  )
}

export function TermsPage() {
  return (
    <Page title="Terms and conditions">
      <H>Using EXAMORA</H>
      <p>EXAMORA is a study tool. Use it to practise and learn, and keep your account and password to yourself.</p>
      <H>Not affiliated</H>
      <p>EXAMORA is an independent platform. It is not run by, endorsed by or affiliated with any examination body.</p>
      <H>Questions and answers</H>
      <p>The practice questions are written for EXAMORA and are not past exam papers. We work to keep them correct, but mistakes can happen. AI explanations can also be wrong, so check important points with your teacher or textbook.</p>
      <H>No guarantee</H>
      <p>Practising here does not guarantee any exam result.</p>
      <H>Fair use</H>
      <p>Do not misuse the service, try to break it, or copy its content in bulk. We may change or stop the service, or close accounts that break these terms.</p>
    </Page>
  )
}
