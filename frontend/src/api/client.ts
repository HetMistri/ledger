/**
 * Thin fetch wrapper for TreatyLedger API calls (no Axios per ADR-005).
 *
 * Base URL resolution:
 * - Reads VITE_API_BASE_URL when set.
 * - Defaults to same-origin ("") so dev requests flow through Vite's /v1 proxy.
 * - Prevents duplicate "/v1/v1/..." segments when VITE_API_BASE_URL ends with "/v1".
 */

import type { ApiErrorPayload } from '../types/api.ts'

export class ApiError extends Error {
  readonly status: number
  readonly code?: string
  readonly isNetworkError: boolean

  constructor(
    message: string,
    options: { status: number; code?: string; isNetworkError?: boolean },
  ) {
    super(message)
    this.name = 'ApiError'
    this.status = options.status
    this.code = options.code
    this.isNetworkError = options.isNetworkError ?? false
  }

  get isAuthError(): boolean {
    return this.status === 401 || this.status === 403
  }
}

export function getApiBaseUrl(): string {
  const raw = import.meta.env.VITE_API_BASE_URL
  if (typeof raw !== 'string') return ''
  return raw.trim().replace(/\/+$/, '')
}

export function buildApiUrl(path: string): string {
  const normalizedPath = path.startsWith('/') ? path : `/${path}`
  const baseUrl = getApiBaseUrl()

  if (!baseUrl) {
    return normalizedPath
  }

  // Avoid /v1/v1/... when baseUrl already includes the /v1 prefix.
  if (baseUrl.endsWith('/v1') && normalizedPath.startsWith('/v1/')) {
    return `${baseUrl.slice(0, -3)}${normalizedPath}`
  }

  return `${baseUrl}${normalizedPath}`
}

function extractErrorMessage(payload: unknown, fallback: string): { message: string; code?: string } {
  if (!payload || typeof payload !== 'object') {
    return { message: fallback }
  }

  const typed = payload as ApiErrorPayload
  if (typeof typed.detail === 'string' && typed.detail.trim().length > 0) {
    return { message: typed.detail, code: typed.code }
  }

  if (Array.isArray(typed.detail) && typed.detail.length > 0) {
    const first = typed.detail[0]
    if (first && typeof first.msg === 'string') {
      const loc = Array.isArray(first.loc) ? first.loc.join('.') : ''
      return {
        message: loc ? `${loc}: ${first.msg}` : first.msg,
        code: typed.code,
      }
    }
  }

  if (typeof typed.message === 'string' && typed.message.trim().length > 0) {
    return { message: typed.message, code: typed.code }
  }

  return { message: fallback, code: typed.code }
}

export interface RequestOptions {
  method?: 'GET' | 'POST' | 'PUT' | 'PATCH' | 'DELETE'
  body?: unknown
  signal?: AbortSignal
  headers?: Record<string, string>
}

export async function apiRequest<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const url = buildApiUrl(path)
  const method = options.method ?? 'GET'

  const headers: Record<string, string> = {
    Accept: 'application/json',
    ...options.headers,
  }

  let body: BodyInit | undefined
  if (options.body !== undefined) {
    headers['Content-Type'] = 'application/json'
    body = JSON.stringify(options.body)
  }

  let response: Response
  try {
    response = await fetch(url, {
      method,
      headers,
      body,
      signal: options.signal,
    })
  } catch (err) {
    if (err instanceof DOMException && err.name === 'AbortError') {
      throw err
    }
    throw new ApiError(
      'Unable to reach the TreatyLedger backend API. Verify the server is running and CORS/proxy settings are configured.',
      { status: 0, code: 'NETWORK_ERROR', isNetworkError: true },
    )
  }

  if (!response.ok) {
    let payload: unknown = null
    const contentType = response.headers.get('content-type') ?? ''
    if (contentType.includes('application/json')) {
      try {
        payload = await response.json()
      } catch {
        payload = null
      }
    } else {
      try {
        const text = await response.text()
        if (text.trim()) payload = { message: text.trim() }
      } catch {
        payload = null
      }
    }

    const fallback =
      response.status === 401
        ? 'Authentication required. Please sign in to access this resource.'
        : response.status === 403
          ? 'Access denied. You do not have permission to perform this action.'
          : response.status === 404
            ? 'The requested API endpoint or record was not found.'
            : `Request failed with status ${response.status}.`

    const { message, code } = extractErrorMessage(payload, fallback)
    throw new ApiError(message, { status: response.status, code })
  }

  if (response.status === 204) {
    return undefined as T
  }

  const contentType = response.headers.get('content-type') ?? ''
  if (!contentType.includes('application/json')) {
    return undefined as T
  }

  return (await response.json()) as T
}
