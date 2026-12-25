/**
 * Thin fetch wrapper for TreatyLedger API calls (no Axios per ADR-005).
 * Aligned with accepted ADR-006:
 * - Error envelope: { "error": { "code": str, "message": str, "details": str[] } }
 * - Optional Authorization: Bearer <token> held in memory only (no localStorage secrets)
 * - Supports both JSON and raw application/octet-stream requests (POST /v1/treaties)
 * - Prevents duplicate "/v1/v1/..." segments when VITE_API_BASE_URL ends with "/v1"
 */

import type { ApiErrorEnvelope } from '../types/api.ts'

export class ApiError extends Error {
  readonly status: number
  readonly code?: string
  readonly details: string[]
  readonly isNetworkError: boolean

  constructor(
    message: string,
    options: {
      status: number
      code?: string
      details?: string[]
      isNetworkError?: boolean
    },
  ) {
    super(message)
    this.name = 'ApiError'
    this.status = options.status
    this.code = options.code
    this.details = options.details ?? []
    this.isNetworkError = options.isNetworkError ?? false
  }

  get isAuthError(): boolean {
    return this.status === 401 || this.status === 403
  }

  get isNotImplemented(): boolean {
    return this.status === 501 || this.code === 'service_not_available'
  }
}

/** In-memory bearer token (never persisted to disk/localStorage). */
let inMemoryBearerToken: string | null = null

export function setApiBearerToken(token: string | null): void {
  const cleaned = token?.trim() ?? ''
  inMemoryBearerToken = cleaned.length > 0 ? cleaned : null
}

export function getApiBearerToken(): string | null {
  return inMemoryBearerToken
}

export function getApiBaseUrl(): string {
  const raw =
    typeof import.meta !== 'undefined' && import.meta.env
      ? import.meta.env.VITE_API_BASE_URL
      : undefined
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

export function extractErrorEnvelope(
  payload: unknown,
  fallback: string,
): { message: string; code?: string; details: string[] } {
  if (!payload || typeof payload !== 'object') {
    return { message: fallback, details: [] }
  }

  const typed = payload as ApiErrorEnvelope
  if (typed.error && typeof typed.error === 'object') {
    const code = typeof typed.error.code === 'string' ? typed.error.code : undefined
    const details = Array.isArray(typed.error.details)
      ? typed.error.details.filter((item): item is string => typeof item === 'string')
      : []
    const baseMsg =
      typeof typed.error.message === 'string' && typed.error.message.trim().length > 0
        ? typed.error.message
        : fallback
    return { message: baseMsg, code, details }
  }

  if (typeof typed.detail === 'string' && typed.detail.trim().length > 0) {
    return { message: typed.detail, details: [] }
  }

  if (typeof typed.message === 'string' && typed.message.trim().length > 0) {
    return { message: typed.message, details: [] }
  }

  return { message: fallback, details: [] }
}

export interface RequestOptions {
  method?: 'GET' | 'POST' | 'PUT' | 'PATCH' | 'DELETE'
  body?: unknown
  rawBody?: BodyInit
  contentType?: string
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

  if (inMemoryBearerToken && !headers.Authorization) {
    headers.Authorization = `Bearer ${inMemoryBearerToken}`
  }

  let body: BodyInit | undefined
  if (options.rawBody !== undefined) {
    headers['Content-Type'] = options.contentType ?? 'application/octet-stream'
    body = options.rawBody
  } else if (options.body !== undefined) {
    headers['Content-Type'] = options.contentType ?? 'application/json'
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
      'Unable to reach the TreatyLedger backend API. Verify the server is running and proxy/CORS settings are configured.',
      { status: 0, code: 'network_error', isNetworkError: true },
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
        ? 'Authentication required. Set a valid Bearer token or verify backend TL_AUTH_MODE.'
        : response.status === 403
          ? 'Access denied. This action requires a higher role (e.g. admin for rule activation).'
          : response.status === 404
            ? 'The requested API endpoint or record was not found.'
            : response.status === 501
              ? 'This backend service port is not wired up yet (501 service_not_available).'
              : `Request failed with status ${response.status}.`

    const { message, code, details } = extractErrorEnvelope(payload, fallback)
    throw new ApiError(message, { status: response.status, code, details })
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
