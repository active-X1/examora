const TIPS = [
  ['Practise against the clock', 'Do timed exams regularly so the real time limit feels normal. Speed comes from repetition, not from rushing on the day.'],
  ['Read the whole question', 'Words like NOT, EXCEPT and ONLY change the answer completely. Read to the end before you look at the options.'],
  ['Skip, then come back', 'If a question is eating your time, move on and return to it. Easy marks later are worth more than one stubborn question now.'],
  ['Cross out what you know is wrong', 'Removing options you are sure about raises your odds, and often leaves only one that makes sense.'],
  ['Learn from every mistake', 'After each exam, open the review. Read the explanation for each wrong answer, and ask the AI tutor if it still does not click.'],
  ['Little and often beats cramming', 'Twenty focused minutes every day sticks better than one long night before the exam.'],
  ['Practise on a computer', 'If your exam is computer-based, get used to a screen, a mouse and on-screen navigation well before the day.'],
  ['Look after yourself', 'Sleep, eat and drink water. A rested brain recalls more than a tired one that studied an extra hour.'],
]

export default function TipsPage() {
  return (
    <main className="mx-auto max-w-md px-5 pb-10 pt-5">
      <h1 className="text-2xl font-black text-ink">Study tips</h1>
      <p className="text-slate-600">Small habits that add up.</p>
      <div className="mt-5 grid gap-3">
        {TIPS.map(([title, body], i) => (
          <details key={title} className="group rounded-2xl border border-slate-200 bg-white p-4" open={i === 0}>
            <summary className="flex cursor-pointer list-none items-center gap-3 font-bold text-ink">
              <span className="grid h-8 w-8 flex-none place-items-center rounded-lg bg-mint text-sm font-black">{i + 1}</span>
              {title}
            </summary>
            <p className="mt-3 pl-11 leading-7 text-slate-600">{body}</p>
          </details>
        ))}
      </div>
    </main>
  )
}
