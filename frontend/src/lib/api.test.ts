import { describe, expect, it, vi } from 'vitest'
import { api, ApiError, apiUrl, isStaticDemo } from './api'

const { analyzeInBrowser } = vi.hoisted(() => ({ analyzeInBrowser: vi.fn() }))
vi.mock('./dermatologyBrowser', () => ({ analyzeInBrowser }))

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

describe('predictDiabetes', () => {
  const input = {
    Pregnancies: 1, Glucose: 100, BloodPressure: 70, SkinThickness: 20,
    Insulin: 80, BMI: 25, DiabetesPedigreeFunction: 0.3, Age: 30,
  }

  it('maps 422 to a readable validation message', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(new Response(JSON.stringify({ detail: [{ loc: ['body', 'Age'] }] }), { status: 422 })))
    await expect(api.predictDiabetes(input)).rejects.toMatchObject({ status: 422, message: 'Some values are outside the accepted range.' })
  })

  it('uses a string detail from the backend when present', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(new Response(JSON.stringify({ detail: 'Model not available' }), { status: 503 })))
    await expect(api.predictDiabetes(input)).rejects.toMatchObject({ status: 503, message: 'Model not available' })
  })

  it('sends JSON with both Accept and Content-Type headers', async () => {
    const fetchMock = vi.fn().mockResolvedValue(new Response('{}'))
    vi.stubGlobal('fetch', fetchMock)
    await api.predictDiabetes(input)
    expect(fetchMock.mock.calls[0][1].headers).toEqual({ Accept: 'application/json', 'Content-Type': 'application/json' })
  })

  it('uses the D5 endpoint, not the Experiment 0 one', async () => {
    const fetchMock = vi.fn().mockResolvedValue(new Response('{}'))
    vi.stubGlobal('fetch', fetchMock)
    await api.predictDiabetes(input)
    expect(fetchMock.mock.calls[0][0]).toBe('/api/v1/diabetes/d5/predict')
  })
})

describe('analyzeSkinImage', () => {
  const image = new Blob([new Uint8Array([0xff, 0xd8, 0xff])], { type: 'image/jpeg' })

  it('uses a string 422 detail from the backend instead of the generic range message', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(new Response(JSON.stringify({ detail: 'The file could not be read as an image.' }), { status: 422 })))
    await expect(api.analyzeSkinImage(image)).rejects.toMatchObject({ status: 422, message: 'The file could not be read as an image.' })
  })

  it('scores the image in the browser in the static demo and never uploads it', async () => {
    vi.stubEnv('VITE_DEMO_MODE', 'static')
    const fetchMock = vi.fn()
    vi.stubGlobal('fetch', fetchMock)
    const result = { predicted_class: 'nv' }
    analyzeInBrowser.mockResolvedValue(result)
    await expect(api.analyzeSkinImage(image)).resolves.toBe(result)
    expect(analyzeInBrowser).toHaveBeenCalledWith(image)
    expect(fetchMock).not.toHaveBeenCalled()
  })

  it('reports an in-browser failure as an ApiError with its message', async () => {
    vi.stubEnv('VITE_DEMO_MODE', 'static')
    analyzeInBrowser.mockRejectedValue(new Error('Only JPEG and PNG images are accepted.'))
    await expect(api.analyzeSkinImage(image)).rejects.toMatchObject({ name: 'ApiError', message: 'Only JPEG and PNG images are accepted.' })
  })
})

describe('static demo mode (GitHub Pages)', () => {
  const input = {
    Pregnancies: 1, Glucose: 100, BloodPressure: 70, SkinThickness: 20,
    Insulin: 80, BMI: 25, DiabetesPedigreeFunction: 0.3, Age: 30,
  }
  // Synthetic parameters: z = intercept = 0 → score 0.5.
  const params = {
    model_name: 'Synthetic LR', model_version: 'test', intercept: 0,
    features: Object.keys(input).map((name) => ({ name, zero_is_missing: false, median: null, mean: 0, scale: 1, coef: 0 })),
  }

  it('is off unless VITE_DEMO_MODE is "static"', () => {
    expect(isStaticDemo(undefined)).toBe(false)
    expect(isStaticDemo('static')).toBe(true)
  })

  it('reports an unavailable model without calling the backend', async () => {
    vi.stubEnv('VITE_DEMO_MODE', 'static')
    const fetchMock = vi.fn().mockResolvedValue(new Response('missing', { status: 404 }))
    vi.stubGlobal('fetch', fetchMock)
    await expect(api.predictDiabetes(input)).rejects.toThrow('The demo model is not available on this site.')
    expect(fetchMock.mock.calls[0][0]).toBe('/models/pima-d5-lr.json')
  })

  it('scores in the browser from the exported parameters and never posts the inputs', async () => {
    vi.stubEnv('VITE_DEMO_MODE', 'static')
    const fetchMock = vi.fn().mockResolvedValue(new Response(JSON.stringify(params)))
    vi.stubGlobal('fetch', fetchMock)
    const result = await api.predictDiabetes(input)
    expect(result.positive_class_score).toBeCloseTo(0.5, 12)
    expect(result.model_version).toBe('test (in-browser)')
    expect(fetchMock).toHaveBeenCalledTimes(1)
    expect(fetchMock.mock.calls[0][1].method).toBeUndefined()
  })

  it('reads the module catalogue from the build-time snapshot', async () => {
    vi.stubEnv('VITE_DEMO_MODE', 'static')
    const fetchMock = vi.fn().mockResolvedValue(new Response('{}'))
    vi.stubGlobal('fetch', fetchMock)
    await api.info()
    expect(fetchMock.mock.calls[0][0]).toBe('/api-info.json')
  })
})
