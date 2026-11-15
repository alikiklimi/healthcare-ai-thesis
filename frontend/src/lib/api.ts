import type { ApiInfo, HealthStatus } from './types'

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

async function getJson<T>(path: string, signal?: AbortSignal): Promise<T> {
  let response: Response
  try {
    response = await fetch(apiUrl(path), { headers: { Accept: 'application/json' }, signal })
  } catch (err) {
    if (err instanceof DOMException && err.name === 'AbortError') throw err
    throw new ApiError('Backend unreachable')
  }
  if (!response.ok) throw new ApiError(`Request failed with ${response.status}`, response.status)
  return (await response.json()) as T
}

export const api = {
  health: (signal?: AbortSignal) => getJson<HealthStatus>('/health', signal),
  info: (signal?: AbortSignal) => getJson<ApiInfo>('/api/v1/info', signal),
}
