/**
 * The dermatology research model running in the visitor's browser (static GitHub Pages build).
 *
 * Same model, preprocessing, checks and response as the backend endpoint (decision #41 model,
 * `backend/app/services/dermatology_onnx.py` and `dermatology_model.py`), so the page shows identical
 * results. The model file is published with the site (Alice approved, 2026-12-07) and is used only if
 * its SHA-256 equals the pinned value. The image never leaves the browser.
 */
import { en } from '../i18n/en'
import { preprocessRgba, IMAGE_SIZE } from './dermatologyPreprocess'
import type { DermatologyAnalysis, ImageMediaType } from './types'

export const CLASSES = ['akiec', 'bcc', 'bkl', 'df', 'mel', 'nv', 'vasc']
export const MODEL_VERSION = 'resnet18-foldall-lr0.0003-20261206T193135Z'
export const MODEL_SHA256 = 'db218a9d0a70175d9b1d9c00a41a46fc388927cc3ff42fc587f3af3dd52c9550'
export const MODEL_FILE = 'models/dermatology_resnet18.onnx'
const MIN_SIDE = 32
const MAX_SIDE = 4096

// The backend's English texts; translateServer() maps them to the active language.
const s = en.server

export interface DecodedImage {
  rgba: Uint8ClampedArray
  width: number
  height: number
}
export type RunModel = (input: Float32Array) => Promise<Float32Array>

function sniff(bytes: Uint8Array): ImageMediaType | null {
  if (bytes.length >= 3 && bytes[0] === 0xff && bytes[1] === 0xd8 && bytes[2] === 0xff) return 'image/jpeg'
  const sig = [0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]
  if (bytes.length >= 8 && sig.every((b, i) => bytes[i] === b)) return 'image/png'
  return null
}

/** An animated PNG declares an acTL chunk before its first image data chunk. */
function isAnimatedPng(bytes: Uint8Array): boolean {
  const view = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength)
  for (let at = 8; at + 8 <= bytes.length; ) {
    const type = String.fromCharCode(...bytes.subarray(at + 4, at + 8))
    if (type === 'acTL') return true
    if (type === 'IDAT') return false
    at += 12 + view.getUint32(at)
  }
  return false
}

/** The backend's content checks on the raw bytes; returns its error text, or null if acceptable. */
export function checkImageBytes(bytes: Uint8Array, declared: string): string | null {
  if (bytes.length === 0) return s.emptyUpload
  const actual = sniff(bytes)
  if (!actual) return s.onlyJpegPng
  if (declared !== actual) return s.typeMismatch
  if (actual === 'image/png' && isAnimatedPng(bytes)) return s.animated
  return null
}

export async function sha256Hex(data: ArrayBuffer): Promise<string> {
  const digest = await crypto.subtle.digest('SHA-256', data)
  return [...new Uint8Array(digest)].map((b) => b.toString(16).padStart(2, '0')).join('')
}

/** Refuse any model file other than the pinned research model. */
export async function verifyModel(bytes: ArrayBuffer): Promise<void> {
  if ((await sha256Hex(bytes)) !== MODEL_SHA256) throw new Error(s.dermModelMismatch)
}

/** Validated pixels → the same response object as POST /api/v1/dermatology/analyze. */
export async function analyzeDecoded(
  image: DecodedImage,
  mediaType: ImageMediaType,
  run: RunModel,
): Promise<DermatologyAnalysis> {
  const { width, height } = image
  if (Math.min(width, height) < MIN_SIDE || Math.max(width, height) > MAX_SIDE) {
    throw new Error(s.dimensions(String(MIN_SIDE), String(MAX_SIDE)))
  }
  const logits = Array.from(await run(preprocessRgba(image.rgba, width, height)))
  const top = Math.max(...logits)
  const exp = logits.map((v) => Math.exp(v - top))
  const total = exp.reduce((a, v) => a + v, 0)
  const scores = exp.map((v) => v / total)
  return {
    image: { media_type: mediaType, width, height },
    model: { name: s.modelName, version: MODEL_VERSION, is_placeholder: false },
    predicted_class: CLASSES[scores.indexOf(Math.max(...scores))],
    class_scores: CLASSES.map((label, i) => ({ label, score: Math.round(scores[i] * 1e4) / 1e4 })),
    labels: [...CLASSES],
    message: s.modelMessage,
    image_retained: false,
    disclaimer: s.dermDisclaimer,
  }
}

/** Decode without colour management or alpha premultiplication, as Pillow reads the file. */
async function decode(file: Blob): Promise<DecodedImage> {
  let bitmap: ImageBitmap
  try {
    bitmap = await createImageBitmap(file, { colorSpaceConversion: 'none', premultiplyAlpha: 'none' })
  } catch {
    throw new Error(s.unreadable)
  }
  const { width, height } = bitmap
  if (Math.min(width, height) < MIN_SIDE || Math.max(width, height) > MAX_SIDE) {
    bitmap.close()
    throw new Error(s.dimensions(String(MIN_SIDE), String(MAX_SIDE)))
  }
  const canvas = new OffscreenCanvas(width, height)
  const ctx = canvas.getContext('2d')
  if (!ctx) throw new Error(s.unreadable)
  ctx.drawImage(bitmap, 0, 0)
  bitmap.close()
  return { rgba: ctx.getImageData(0, 0, width, height).data, width, height }
}

let model: Promise<RunModel> | null = null

/** Download, verify and load the model once; ONNX Runtime Web (WebAssembly) is fetched only now. */
function loadModel(): Promise<RunModel> {
  model ??= (async () => {
    const response = await fetch(`${import.meta.env.BASE_URL}${MODEL_FILE}`).catch(() => null)
    if (!response?.ok) throw new Error(s.dermModelMissing)
    const bytes = await response.arrayBuffer()
    await verifyModel(bytes)
    const ort = await import('onnxruntime-web/wasm')
    ort.env.wasm.numThreads = 1 // GitHub Pages cannot send the headers that threads need
    const session = await ort.InferenceSession.create(new Uint8Array(bytes), { executionProviders: ['wasm'] })
    const shape = [1, 3, IMAGE_SIZE, IMAGE_SIZE]
    return async (input: Float32Array) => {
      const out = await session.run({ [session.inputNames[0]]: new ort.Tensor('float32', input, shape) })
      return out[session.outputNames[0]].data as Float32Array
    }
  })().catch((err: unknown) => {
    model = null
    throw err
  })
  return model
}

/** Check, decode and score one image entirely in the browser. */
export async function analyzeInBrowser(file: Blob): Promise<DermatologyAnalysis> {
  const bytes = new Uint8Array(await file.arrayBuffer())
  const problem = checkImageBytes(bytes, file.type)
  if (problem) throw new Error(problem)
  const mediaType = sniff(bytes) as ImageMediaType
  const image = await decode(file)
  return analyzeDecoded(image, mediaType, await loadModel())
}
