import { analyzeInBrowser } from './dermatologyBrowser'
import { isPimaModelParams, type PimaModelParams, scorePima } from './pimaModel'
import type { ApiInfo, DermatologyAnalysis, DiabetesInput, DiabetesPrediction, HealthStatus } from './types'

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
  try {
    const body: unknown = await response.json()
    // A string detail is a message written for users (e.g. why an image was rejected).
    if (body && typeof body === 'object' && 'detail' in body && typeof body.detail === 'string') {
      return body.detail
    }
  } catch {
    // Non-JSON error body: fall through to the generic message.
  }
  // FastAPI's own 422 has a list of field errors, not a sentence.
  if (response.status === 422) return 'Some values are outside the accepted range.'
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

/** True for the static GitHub Pages build: no backend, the model runs in the browser. */
export function isStaticDemo(mode = import.meta.env.VITE_DEMO_MODE): boolean {
  return mode === 'static'
}

let staticParams: Promise<PimaModelParams> | null = null

/** Load the exported D5 Pima parameters (served next to the static site, never committed). */
function loadStaticParams(signal?: AbortSignal): Promise<PimaModelParams> {
  staticParams ??= requestJson<unknown>(`${import.meta.env.BASE_URL}models/pima-d5-lr.json`, { signal })
    .then((value) => {
      if (!isPimaModelParams(value)) throw new ApiError('Demo model file is malformed')
      return value
    })
    .catch((err: unknown) => {
      staticParams = null
      if (err instanceof DOMException && err.name === 'AbortError') throw err
      throw new ApiError('The demo model is not available on this site.')
    })
  return staticParams
}

export const api = {
  health: (signal?: AbortSignal) => requestJson<HealthStatus>('/health', { signal }),
  info: (signal?: AbortSignal) =>
    // The static build ships a snapshot of /api/v1/info taken from the backend at build time.
    requestJson<ApiInfo>(isStaticDemo() ? `${import.meta.env.BASE_URL}api-info.json` : '/api/v1/info', { signal }),
  /** D5 Pima logistic regression (decision #40); Experiment 0 stays on /api/v1/diabetes/predict. */
  predictDiabetes: async (input: DiabetesInput, signal?: AbortSignal): Promise<DiabetesPrediction> => {
    if (isStaticDemo()) return scorePima(await loadStaticParams(signal), input)
    return requestJson<DiabetesPrediction>('/api/v1/diabetes/d5/predict', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(input),
      signal,
    })
  },
  /**
   * Sends the raw image bytes (not a form) for one request; the backend does not store them.
   * The static demo runs the same model in the browser instead, so the image is never uploaded.
   */
  analyzeSkinImage: async (image: Blob, signal?: AbortSignal): Promise<DermatologyAnalysis> => {
    if (isStaticDemo()) {
      try {
        return await analyzeInBrowser(image)
      } catch (err) {
        throw new ApiError(err instanceof Error ? err.message : String(err))
      }
    }
    return requestJson<DermatologyAnalysis>('/api/v1/dermatology/analyze', {
      method: 'POST',
      headers: { 'Content-Type': image.type },
      body: image,
      signal,
    })
  },
}
