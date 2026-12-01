import type { DiabetesInput, DiabetesPrediction } from './types'

/**
 * In-browser evaluation of the Experiment 0 model, for the static (GitHub Pages) demo.
 *
 * Mirrors backend/app/services/diabetes_model.py + the fitted scikit-learn pipeline:
 * zero → missing for some columns, median imputation, standard scaling, logistic regression.
 * Parameters come from machine-learning/diabetes/training/export_pima_browser.py.
 */
export interface FeatureParams {
  name: keyof DiabetesInput
  zero_is_missing: boolean
  median: number | null
  mean: number
  scale: number
  coef: number
}

export interface PimaModelParams {
  model_name: string
  model_version: string
  intercept: number
  features: FeatureParams[]
}

export const STATIC_DISCLAIMER =
  'Educational research prototype only. Not a medical diagnosis. Computed in your browser; nothing is sent anywhere.'

export function scorePima(params: PimaModelParams, input: DiabetesInput): DiabetesPrediction {
  let z = params.intercept
  for (const f of params.features) {
    let x = input[f.name]
    if (f.zero_is_missing && x === 0) {
      if (f.median === null) throw new Error(`No imputation value for ${f.name}`)
      x = f.median
    }
    z += f.coef * ((x - f.mean) / f.scale)
  }
  return {
    // scikit-learn's LogisticRegression.predict uses decision_function > 0.
    predicted_class: z > 0 ? 1 : 0,
    positive_class_score: 1 / (1 + Math.exp(-z)),
    model_name: params.model_name,
    model_version: `${params.model_version} (in-browser)`,
    disclaimer: STATIC_DISCLAIMER,
  }
}

export function isPimaModelParams(value: unknown): value is PimaModelParams {
  if (!value || typeof value !== 'object') return false
  const v = value as Record<string, unknown>
  return (
    typeof v.intercept === 'number' &&
    typeof v.model_name === 'string' &&
    typeof v.model_version === 'string' &&
    Array.isArray(v.features) &&
    v.features.length === 8 &&
    v.features.every(
      (f: Record<string, unknown>) =>
        typeof f.name === 'string' &&
        typeof f.mean === 'number' &&
        typeof f.scale === 'number' &&
        typeof f.coef === 'number' &&
        typeof f.zero_is_missing === 'boolean' &&
        (f.median === null || typeof f.median === 'number'),
    )
  )
}
