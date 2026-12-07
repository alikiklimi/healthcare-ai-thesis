/**
 * Browser copy of the backend's dermatology preprocessing (backend/app/services/dermatology_onnx.py),
 * which itself reproduces the training evaluation transform: shorter side resized to 256 with
 * Pillow's BILINEAR filter, centre crop 224, scale to [0, 1], ImageNet normalisation, CHW layout.
 *
 * Canvas scaling is not Pillow's filter, so the resize is ported from Pillow (libImaging/Resample.c):
 * a separable triangle filter that widens when downscaling, with 8-bit fixed-point coefficients and a
 * horizontal pass (rounded to 8 bits) followed by a vertical pass. `dermatologyPreprocess.test.ts`
 * checks the result against the backend's own function.
 */

export const IMAGE_SIZE = 224
export const RESIZE = 256
const MEAN = [0.485, 0.456, 0.406].map(Math.fround)
const STD = [0.229, 0.224, 0.225].map(Math.fround)
const PRECISION_BITS = 32 - 8 - 2

/** Python's round(): halves go to the even neighbour (torchvision CenterCrop uses it). */
export function roundHalfEven(x: number): number {
  const r = Math.round(x)
  return Math.abs(x % 1) === 0.5 && r % 2 !== 0 ? r - 1 : r
}

interface Coeffs {
  ksize: number
  bounds: Int32Array // [xmin, count] per output pixel
  kk: Int32Array // fixed-point weights, ksize per output pixel
}

/** Pillow's precompute_coeffs + normalize_coeffs_8bpc for the bilinear filter (support 1). */
function coefficients(inSize: number, outSize: number): Coeffs {
  const scale = inSize / outSize
  const filterscale = Math.max(scale, 1)
  const support = filterscale
  const ksize = Math.ceil(support) * 2 + 1
  const bounds = new Int32Array(outSize * 2)
  const kk = new Int32Array(outSize * ksize)
  const k = new Float64Array(ksize)
  for (let xx = 0; xx < outSize; xx++) {
    const center = (xx + 0.5) * scale
    const ss = 1 / filterscale
    const xmin = Math.max(0, Math.trunc(center - support + 0.5))
    const xmax = Math.min(inSize, Math.trunc(center + support + 0.5)) - xmin
    let ww = 0
    for (let x = 0; x < xmax; x++) {
      const d = Math.abs((x + xmin - center + 0.5) * ss)
      k[x] = d < 1 ? 1 - d : 0
      ww += k[x]
    }
    for (let x = 0; x < xmax; x++) {
      const w = ww !== 0 ? k[x] / ww : k[x]
      kk[xx * ksize + x] = w < 0 ? Math.trunc(-0.5 + w * (1 << PRECISION_BITS)) : Math.trunc(0.5 + w * (1 << PRECISION_BITS))
    }
    bounds[xx * 2] = xmin
    bounds[xx * 2 + 1] = xmax
  }
  return { ksize, bounds, kk }
}

const clip8 = (v: number) => Math.min(255, Math.max(0, v >> PRECISION_BITS))

/** One resampling pass over RGB (3 bytes per pixel) along x (horizontal) or y (vertical). */
function pass(src: Uint8Array, w: number, h: number, outLen: number, horizontal: boolean): Uint8Array {
  const { ksize, bounds, kk } = coefficients(horizontal ? w : h, outLen)
  const ow = horizontal ? outLen : w
  const oh = horizontal ? h : outLen
  const out = new Uint8Array(ow * oh * 3)
  const half = 1 << (PRECISION_BITS - 1)
  for (let y = 0; y < oh; y++) {
    for (let x = 0; x < ow; x++) {
      const i = horizontal ? x : y
      const min = bounds[i * 2]
      const n = bounds[i * 2 + 1]
      for (let c = 0; c < 3; c++) {
        let ss = half
        for (let j = 0; j < n; j++) {
          const p = horizontal ? (y * w + min + j) * 3 + c : ((min + j) * w + x) * 3 + c
          ss += src[p] * kk[i * ksize + j]
        }
        out[(y * ow + x) * 3 + c] = clip8(ss)
      }
    }
  }
  return out
}

/** Decoded RGBA pixels (alpha ignored, as Pillow's convert("RGB") does) → float32 [3, 224, 224]. */
export function preprocessRgba(rgba: Uint8ClampedArray, width: number, height: number): Float32Array {
  let rgb: Uint8Array = new Uint8Array(width * height * 3)
  for (let p = 0; p < width * height; p++) {
    rgb[p * 3] = rgba[p * 4]
    rgb[p * 3 + 1] = rgba[p * 4 + 1]
    rgb[p * 3 + 2] = rgba[p * 4 + 2]
  }
  // torchvision Resize(int): the shorter side becomes RESIZE, the other is truncated proportionally.
  const [w, h] = width <= height
    ? [RESIZE, Math.trunc((RESIZE * height) / width)]
    : [Math.trunc((RESIZE * width) / height), RESIZE]
  // Pillow resamples only the axes whose size changes. It runs the horizontal pass first, unless the
  // height shrinks by more than twice as much as the width (Resample.c, ImagingResampleInner).
  const verticalFirst = height - h > 0 && height - h > (width - w) * 2
  if (verticalFirst) {
    if (h !== height) rgb = pass(rgb, width, height, h, false)
    if (w !== width) rgb = pass(rgb, width, h, w, true)
  } else {
    if (w !== width) rgb = pass(rgb, width, height, w, true)
    if (h !== height) rgb = pass(rgb, w, height, h, false)
  }

  const left = roundHalfEven((w - IMAGE_SIZE) / 2)
  const top = roundHalfEven((h - IMAGE_SIZE) / 2)
  const plane = IMAGE_SIZE * IMAGE_SIZE
  const out = new Float32Array(3 * plane)
  for (let y = 0; y < IMAGE_SIZE; y++) {
    for (let x = 0; x < IMAGE_SIZE; x++) {
      for (let c = 0; c < 3; c++) {
        const v = Math.fround(rgb[((top + y) * w + left + x) * 3 + c] / 255)
        out[c * plane + y * IMAGE_SIZE + x] = Math.fround(Math.fround(v - MEAN[c]) / STD[c])
      }
    }
  }
  return out
}
