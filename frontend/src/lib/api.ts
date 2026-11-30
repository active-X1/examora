const BASE = (import.meta.env.VITE_API_BASE_URL as string | undefined) ?? '/api/v1'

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
  if (method !== 'GET') {
    headers['Content-Type'] = 'application/json'
    headers['X-CSRFToken'] = await ensureCsrf()
  }
  let response: Response
  try {
    response = await fetch(`${BASE}${path}`, {
      method,
      headers,
      credentials: 'include',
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
