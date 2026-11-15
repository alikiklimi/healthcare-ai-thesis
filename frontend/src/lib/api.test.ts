import { describe, expect, it, vi } from 'vitest'
import { api, ApiError, apiUrl } from './api'

describe('apiUrl', () => {
  it('joins base and path without double slashes', () => {
    expect(apiUrl('/api/v1/info', 'http://localhost:8000/')).toBe('http://localhost:8000/api/v1/info')
    expect(apiUrl('health', 'http://x')).toBe('http://x/health')
  })

  it('returns a relative path when base is empty', () => {
    expect(apiUrl('/health', '')).toBe('/health')
  })
})

describe('api client', () => {
  it('parses JSON on success', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(new Response(JSON.stringify({ status: 'ok', mode: 'research_prototype' }))))
    await expect(api.health()).resolves.toEqual({ status: 'ok', mode: 'research_prototype' })
  })

  it('throws ApiError with status on HTTP errors', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(new Response('nope', { status: 503 })))
    await expect(api.info()).rejects.toMatchObject({ name: 'ApiError', status: 503 })
  })

  it('throws ApiError when the network fails', async () => {
    vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new TypeError('Failed to fetch')))
    await expect(api.info()).rejects.toBeInstanceOf(ApiError)
  })
})
