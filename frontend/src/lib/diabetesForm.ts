import { en, type Messages } from '../i18n/en'
import type { DiabetesInput } from './types'

export type Field = keyof DiabetesInput

export interface FieldSpec {
  key: Field
  min: number
  max: number
  integer?: boolean
}

// Ranges mirror backend/app/schemas/diabetes.py (the backend re-validates). Labels live in the dictionaries.
export const FIELDS: readonly FieldSpec[] = [
  { key: 'Pregnancies', min: 0, max: 20, integer: true },
  { key: 'Glucose', min: 0, max: 300 },
  { key: 'BloodPressure', min: 0, max: 200 },
  { key: 'SkinThickness', min: 0, max: 100 },
  { key: 'Insulin', min: 0, max: 1000 },
  { key: 'BMI', min: 0, max: 80 },
  { key: 'DiabetesPedigreeFunction', min: 0, max: 3 },
  { key: 'Age', min: 21, max: 120, integer: true },
]

/** Example values the demo form starts with (also shown on the home page card). */
export const DEMO_DEFAULTS: Readonly<Record<Field, string>> = {
  Pregnancies: '2',
  Glucose: '135',
  BloodPressure: '78',
  SkinThickness: '25',
  Insulin: '110',
  BMI: '28.5',
  DiabetesPedigreeFunction: '0.45',
  Age: '35',
}

/** Returns an error message, or null if the raw text is a valid value for the field. */
export function validateField(spec: FieldSpec, raw: string, t: Messages['diabetesDemo'] = en.diabetesDemo): string | null {
  const text = raw.trim()
  if (text === '') return t.required
  const value = Number(text)
  if (!Number.isFinite(value)) return t.notNumber
  if (spec.integer && !Number.isInteger(value)) return t.notWhole
  if (value < spec.min || value > spec.max) return t.range(String(spec.min), String(spec.max))
  return null
}
