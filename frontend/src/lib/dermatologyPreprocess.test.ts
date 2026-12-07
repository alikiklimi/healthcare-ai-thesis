import { describe, expect, it } from 'vitest'
import fixture from './__fixtures__/dermPreprocess.json'
import { IMAGE_SIZE, preprocessRgba, roundHalfEven } from './dermatologyPreprocess'

/** The same formula as frontend/scripts/make_derm_preprocess_fixture.py, as RGBA. */
function pixels(w: number, h: number): Uint8ClampedArray {
  const out = new Uint8ClampedArray(w * h * 4)
  for (let y = 0; y < h; y++) {
    for (let x = 0; x < w; x++) {
      for (let c = 0; c < 3; c++) out[(y * w + x) * 4 + c] = (x * x * 3 + y * 5 + x * y + c * 71 + (x ^ y) * 11) & 255
      out[(y * w + x) * 4 + 3] = 255
    }
  }
  return out
}

describe('dermatology preprocessing in the browser', () => {
  it.each(fixture.cases.map((c) => [`${c.width}×${c.height}`, c] as const))(
    'matches the backend (Pillow) preprocessing for a %s image',
    (_, c) => {
      const x = preprocessRgba(pixels(c.width, c.height), c.width, c.height)
      expect(x.length).toBe(3 * IMAGE_SIZE * IMAGE_SIZE)
      let worst = 0
      c.indices.forEach((i, k) => (worst = Math.max(worst, Math.abs(x[i] - c.values[k]))))
      expect(worst).toBeLessThan(1e-6)
      const sum = x.reduce((a, v) => a + v, 0)
      expect(Math.abs(sum - c.sum)).toBeLessThan(1e-2)
    },
  )

  it("rounds crop offsets like Python's round() (half to even)", () => {
    expect([roundHalfEven(58.5), roundHalfEven(59.5), roundHalfEven(16), roundHalfEven(0.5)]).toEqual([58, 60, 16, 0])
  })
})
