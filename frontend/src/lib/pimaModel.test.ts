import { describe, expect, it } from 'vitest'
import { isPimaModelParams, type PimaModelParams, scorePima } from './pimaModel'
import type { DiabetesInput } from './types'

// Synthetic parameters only: the real exported model is never committed.
const names: (keyof DiabetesInput)[] = [
  'Pregnancies',
  'Glucose',
  'BloodPressure',
  'SkinThickness',
  'Insulin',
  'BMI',
  'DiabetesPedigreeFunction',
  'Age',
]
const zeroMissing = new Set(['Glucose', 'BloodPressure', 'SkinThickness', 'Insulin', 'BMI'])

const params: PimaModelParams = {
  model_name: 'Synthetic LR',
  model_version: 'test',
  intercept: -1,
  features: names.map((name) => ({
    name,
    zero_is_missing: zeroMissing.has(name),
    median: zeroMissing.has(name) ? 10 : null,
    mean: 5,
    scale: 2,
    coef: name === 'Glucose' ? 1 : 0,
  })),
}

const input = (glucose: number): DiabetesInput => ({
  Pregnancies: 1,
  Glucose: glucose,
  BloodPressure: 70,
  SkinThickness: 20,
  Insulin: 80,
  BMI: 30,
  DiabetesPedigreeFunction: 0.5,
  Age: 30,
})

describe('scorePima', () => {
  it('standardises, applies the logistic function and thresholds the decision at 0', () => {
    // z = -1 + 1 * (7 - 5) / 2 = 0 → score 0.5, class 0 (sklearn predicts 1 only when z > 0)
    const atBoundary = scorePima(params, input(7))
    expect(atBoundary.positive_class_score).toBeCloseTo(0.5, 12)
    expect(atBoundary.predicted_class).toBe(0)

    // z = -1 + (9 - 5) / 2 = 1
    const positive = scorePima(params, input(9))
    expect(positive.positive_class_score).toBeCloseTo(1 / (1 + Math.exp(-1)), 12)
    expect(positive.predicted_class).toBe(1)
  })

  it('treats zero as missing and imputes the median for flagged columns', () => {
    // Glucose 0 → median 10 → z = -1 + (10 - 5) / 2 = 1.5
    expect(scorePima(params, input(0)).positive_class_score).toBeCloseTo(1 / (1 + Math.exp(-1.5)), 12)
  })

  it('labels the output as in-browser and non-diagnostic', () => {
    const result = scorePima(params, input(9))
    expect(result.model_version).toBe('test (in-browser)')
    expect(result.disclaimer).toMatch(/not a medical diagnosis/i)
  })
})

describe('isPimaModelParams', () => {
  it('accepts well-formed parameters and rejects malformed ones', () => {
    expect(isPimaModelParams(params)).toBe(true)
    expect(isPimaModelParams(null)).toBe(false)
    expect(isPimaModelParams({ ...params, features: params.features.slice(1) })).toBe(false)
    expect(isPimaModelParams({ ...params, intercept: '1' })).toBe(false)
  })
})
