import { useEffect, useRef } from 'react'
import { useLocation, useNavigate } from 'react-router-dom'
import { IS_NATIVE } from './api'
import { toast } from './toast'

// Screens where Back means "leave the app" (press twice). Everywhere else Back goes to the previous screen.
const EXIT_PATHS = new Set(['/', '/welcome', '/login'])

export function useNativeBack() {
  const { pathname } = useLocation()
  const navigate = useNavigate()
  const current = useRef(pathname)
  const lastPress = useRef(0)

  useEffect(() => { current.current = pathname }, [pathname])

  useEffect(() => {
    if (!IS_NATIVE) return
    let cancelled = false
    let remove: (() => Promise<void>) | undefined
    void import('@capacitor/app').then(async ({ App }) => {
      const handle = await App.addListener('backButton', () => {
        if (!EXIT_PATHS.has(current.current)) {
          if (window.history.length > 1) navigate(-1)
          else navigate('/', { replace: true })
          return
        }
        const now = Date.now()
        if (now - lastPress.current < 2000) void App.exitApp()
        else {
          lastPress.current = now
          toast('Press back again to exit')
        }
      })
      if (cancelled) void handle.remove()
      else remove = () => handle.remove()
    })
    return () => {
      cancelled = true
      if (remove) void remove()
    }
  }, [navigate])
}
