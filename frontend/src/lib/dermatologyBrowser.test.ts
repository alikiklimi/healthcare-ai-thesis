import { describe, expect, it } from 'vitest'
import { el } from '../i18n/el'
import { en } from '../i18n/en'
import { translateServer } from '../i18n/server'
import {
  CLASSES,
  MODEL_SHA256,
  MODEL_VERSION,
  analyzeDecoded,
  checkImageBytes,
  sha256Hex,
  verifyModel,
} from './dermatologyBrowser'
import { IMAGE_SIZE } from './dermatologyPreprocess'
import backend from '../../../backend/app/services/dermatology_onnx.py?raw'
import manifest from '../../../machine-learning/dermatology/results/ham10000/onnx_export.json'
import pagesWorkflow from '../../../.github/workflows/pages.yml?raw'

const s = en.server

const png = (extra: number[] = []) =>
  new Uint8Array([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a, ...extra])
const chunk = (type: string) => [0, 0, 0, 0, ...[...type].map((c) => c.charCodeAt(0)), 0, 0, 0, 0]

describe('in-browser dermatology model', () => {
  it('pins the same model as the backend and the export manifest', () => {
    expect(backend).toContain(`MODEL_SHA256 = "${MODEL_SHA256}"`)
    expect(backend).toContain(`MODEL_VERSION = "${MODEL_VERSION}"`)
    expect(manifest.onnx_sha256).toBe(MODEL_SHA256)
    expect(manifest.classes).toEqual(CLASSES)
    expect(pagesWorkflow).toContain(`DERM_MODEL_SHA256: ${MODEL_SHA256}`)
  })

  it('checks the content, not the declared type, like the backend', () => {
    expect(checkImageBytes(new Uint8Array(), 'image/png')).toBe(s.emptyUpload)
    expect(checkImageBytes(new Uint8Array([0xff, 0xd8, 0xff, 0xe0]), 'image/jpeg')).toBeNull()
    expect(checkImageBytes(png(chunk('IHDR')), 'image/png')).toBeNull()
    expect(checkImageBytes(png(), 'image/jpeg')).toBe(s.typeMismatch)
    expect(checkImageBytes(new Uint8Array([0x47, 0x49, 0x46, 0x38]), 'image/png')).toBe(s.onlyJpegPng)
    // An animated PNG has an acTL chunk before its image data.
    expect(checkImageBytes(png([...chunk('IHDR'), ...chunk('acTL'), ...chunk('IDAT')]), 'image/png')).toBe(s.animated)
  })

  it('refuses a model file whose SHA-256 differs from the pinned one', async () => {
    const bytes = new TextEncoder().encode('not the model')
    await expect(verifyModel(bytes.buffer)).rejects.toThrow(s.dermModelMismatch)
    expect(await sha256Hex(new TextEncoder().encode('abc').buffer)).toBe(
      'ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad',
    )
  })

  it('returns the backend response shape: softmax scores, highest class, same texts', async () => {
    const seen: number[] = []
    const run = async (x: Float32Array) => {
      seen.push(x.length)
      return Float32Array.from([0, 0, 0, 0, 3, 1, 0]) // logits: mel highest
    }
    const rgba = new Uint8ClampedArray(64 * 48 * 4).fill(128)
    const result = await analyzeDecoded({ rgba, width: 64, height: 48 }, 'image/png', run)
    expect(seen).toEqual([3 * IMAGE_SIZE * IMAGE_SIZE])
    expect(result.image).toEqual({ media_type: 'image/png', width: 64, height: 48 })
    expect(result.predicted_class).toBe('mel')
    expect(result.labels).toEqual(CLASSES)
    const total = result.class_scores.reduce((a, c) => a + c.score, 0)
    expect(total).toBeCloseTo(1, 3)
    expect(result.class_scores.find((c) => c.label === 'mel')?.score).toBeCloseTo(0.7224, 3)
    expect(result.model).toEqual({ name: s.modelName, version: MODEL_VERSION, is_placeholder: false })
    expect(result.message).toBe(s.modelMessage)
    expect(result.disclaimer).toBe(s.dermDisclaimer)
    expect(result.image_retained).toBe(false)
  })

  it('rejects images outside the backend size limits', async () => {
    const run = async () => new Float32Array(7)
    const tiny = { rgba: new Uint8ClampedArray(31 * 40 * 4), width: 31, height: 40 }
    await expect(analyzeDecoded(tiny, 'image/png', run)).rejects.toThrow(
      'Image dimensions must be between 32 and 4096 pixels per side.',
    )
  })

  it('has a Greek version of the new message', () => {
    expect(translateServer(s.dermModelMissing, el)).toBe(el.server.dermModelMissing)
    expect(el.server.dermModelMissing).not.toBe(s.dermModelMissing)
  })
})
