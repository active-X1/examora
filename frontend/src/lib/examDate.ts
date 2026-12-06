const KEY = 'examora.examDate'

export function getExamDate(): string | null {
  try { return localStorage.getItem(KEY) } catch { return null }
}

export function setExamDate(value: string | null) {
  try {
    if (value) localStorage.setItem(KEY, value)
    else localStorage.removeItem(KEY)
  } catch { /* storage unavailable: the date just is not remembered */ }
}

/** Whole days from today until an ISO date (yyyy-mm-dd); negative once it has passed. */
export function daysUntil(iso: string): number {
  const [y, m, d] = iso.split('-').map(Number)
  const now = new Date()
  const today = new Date(now.getFullYear(), now.getMonth(), now.getDate()).getTime()
  return Math.round((new Date(y, m - 1, d).getTime() - today) / 86400000)
}
