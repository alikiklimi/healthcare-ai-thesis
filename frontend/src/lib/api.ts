import type { ApiInfo, DiabetesInput, DiabetesPrediction, HealthStatus } from './types'

export class ApiError extends Error {
  readonly status: number | undefined

  constructor(message: string, status?: number) {
    super(message)
    this.name = 'ApiError'
    this.status = status
  }
}

export function apiUrl(path: string, base = import.meta.env.VITE_API_BASE_URL ?? ''): string {
  return `${base.replace(/\/+$/, '')}${path.startsWith('/') ? path : `/${path}`}`
}

async function errorMessage(response: Response): Promise<string> {
  if (response.status === 422) return 'Some values are outside the accepted range.'
  try {
    const body: unknown = await response.json()
    if (body && typeof body === 'object' && 'detail' in body && typeof body.detail === 'string') {
      return body.detail
    }
  } catch {
    // Non-JSON error body: fall through to the generic message.
  }
  return `Request failed with ${response.status}`
}

async function requestJson<T>(path: string, init: RequestInit = {}): Promise<T> {
  let response: Response
  try {
    response = await fetch(apiUrl(path), {
      ...init,
      headers: { Accept: 'application/json', ...init.headers },
    })
  } catch (err) {
    if (err instanceof DOMException && err.name === 'AbortError') throw err
    throw new ApiError('Backend unreachable')
  }
  if (!response.ok) throw new ApiError(await errorMessage(response), response.status)
  return (await response.json()) as T
}

export const api = {
  health: (signal?: AbortSignal) => requestJson<HealthStatus>('/health', { signal }),
  info: (signal?: AbortSignal) => requestJson<ApiInfo>('/api/v1/info', { signal }),
  predictDiabetes: (input: DiabetesInput, signal?: AbortSignal) =>
    requestJson<DiabetesPrediction>('/api/v1/diabetes/predict', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(input),
      signal,
    }),
}
