const BASE = (import.meta.env.VITE_API_BASE_URL as string | undefined) ?? '/api/v1'

// Web build: session cookie + CSRF (ADR 0002). Android build (VITE_AUTH_MODE=token): bearer token (ADR 0004).
export const IS_NATIVE = import.meta.env.VITE_AUTH_MODE === 'token'
const TOKEN_KEY = 'examora.token'
export const tokenStore = {
  get(): string | null {
    try { return localStorage.getItem(TOKEN_KEY) } catch { return null }
  },
  set(token: string) {
    try { localStorage.setItem(TOKEN_KEY, token) } catch { /* storage unavailable: user must sign in again next launch */ }
  },
  clear() {
    try { localStorage.removeItem(TOKEN_KEY) } catch { /* nothing stored */ }
  },
}

export class ApiRequestError extends Error {
  status: number
  code: string
  fields: Record<string, unknown>
  constructor(status: number, code: string, message: string, fields: Record<string, unknown> = {}) {
    super(message)
    this.status = status
    this.code = code
    this.fields = fields
  }
}

function csrfCookie(): string | null {
  const match = document.cookie.match(/(?:^|; )csrftoken=([^;]+)/)
  return match ? decodeURIComponent(match[1]) : null
}

async function ensureCsrf(): Promise<string> {
  const existing = csrfCookie()
  if (existing) return existing
  await fetch(`${BASE}/auth/csrf/`, { credentials: 'include' })
  return csrfCookie() ?? ''
}

export async function api<T>(path: string, options: { method?: string; body?: unknown } = {}): Promise<T> {
  const method = options.method ?? 'GET'
  const headers: Record<string, string> = { Accept: 'application/json' }
  if (method !== 'GET') headers['Content-Type'] = 'application/json'
  if (IS_NATIVE) {
    const token = tokenStore.get()
    if (token) headers.Authorization = `Token ${token}`
  } else if (method !== 'GET') {
    headers['X-CSRFToken'] = await ensureCsrf()
  }
  let response: Response
  try {
    response = await fetch(`${BASE}${path}`, {
      method,
      headers,
      credentials: IS_NATIVE ? 'omit' : 'include',
      body: options.body === undefined ? undefined : JSON.stringify(options.body),
    })
  } catch {
    throw new ApiRequestError(0, 'NETWORK_ERROR', 'Cannot reach the server. Check your connection and try again.')
  }
  const payload = await response.json().catch(() => null)
  if (!response.ok) {
    const err = payload?.error
    throw new ApiRequestError(
      response.status,
      err?.code ?? 'ERROR',
      err?.message ?? 'Something went wrong.',
      err?.fields ?? {},
    )
  }
  return payload.data as T
}
