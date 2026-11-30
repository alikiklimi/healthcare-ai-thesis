import type { DiabetesInput } from './types'

export type Field = keyof DiabetesInput

export interface FieldSpec {
  key: Field
  label: string
  min: number
  max: number
  integer?: boolean
}

// Ranges mirror backend/app/schemas/diabetes.py (the backend re-validates).
export const FIELDS: readonly FieldSpec[] = [
  { key: 'Pregnancies', label: 'Pregnancies', min: 0, max: 20, integer: true },
  { key: 'Glucose', label: 'Glucose (mg/dL)', min: 0, max: 300 },
  { key: 'BloodPressure', label: 'Diastolic blood pressure (mm Hg)', min: 0, max: 200 },
  { key: 'SkinThickness', label: 'Skin thickness (mm)', min: 0, max: 100 },
  { key: 'Insulin', label: 'Insulin (µU/mL)', min: 0, max: 1000 },
  { key: 'BMI', label: 'BMI (kg/m²)', min: 0, max: 80 },
  { key: 'DiabetesPedigreeFunction', label: 'Diabetes pedigree function', min: 0, max: 3 },
  { key: 'Age', label: 'Age (years)', min: 21, max: 120, integer: true },
]

/** Returns an error message, or null if the raw text is a valid value for the field. */
export function validateField(spec: FieldSpec, raw: string): string | null {
  const text = raw.trim()
  if (text === '') return 'Required'
  const value = Number(text)
  if (!Number.isFinite(value)) return 'Must be a number'
  if (spec.integer && !Number.isInteger(value)) return 'Must be a whole number'
  if (value < spec.min || value > spec.max) return `Must be between ${spec.min} and ${spec.max}`
  return null
}
