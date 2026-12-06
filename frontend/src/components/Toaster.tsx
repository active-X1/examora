import { useEffect, useState } from 'react'

export default function Toaster() {
  const [message, setMessage] = useState<string | null>(null)
  useEffect(() => {
    let timer: ReturnType<typeof setTimeout> | undefined
    const onToast = (e: Event) => {
      setMessage((e as CustomEvent<string>).detail)
      clearTimeout(timer)
      timer = setTimeout(() => setMessage(null), 2200)
    }
    window.addEventListener('examora:toast', onToast)
    return () => {
      window.removeEventListener('examora:toast', onToast)
      clearTimeout(timer)
    }
  }, [])
  if (!message) return null
  return <p role="status" className="fixed bottom-6 left-1/2 z-50 -translate-x-1/2 rounded-full bg-ink px-5 py-2 text-sm font-semibold text-white shadow-soft">{message}</p>
}
