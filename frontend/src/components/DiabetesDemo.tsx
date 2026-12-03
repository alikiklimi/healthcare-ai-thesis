import { useState } from 'react'
import { useI18n } from '../i18n/core'
import { translateServer } from '../i18n/server'
import { api } from '../lib/api'
import { type Field, FIELDS, validateField } from '../lib/diabetesForm'
import type { DiabetesInput, DiabetesPrediction } from '../lib/types'

type FormValues = Record<Field, string>

const initialValues: FormValues = {
  Pregnancies: '2',
  Glucose: '135',
  BloodPressure: '78',
  SkinThickness: '25',
  Insulin: '110',
  BMI: '28.5',
  DiabetesPedigreeFunction: '0.45',
  Age: '35',
}

function toInput(values: FormValues): DiabetesInput {
  return Object.fromEntries(FIELDS.map(({ key }) => [key, Number(values[key].trim())])) as unknown as DiabetesInput
}

export function DiabetesDemo() {
  const [values, setValues] = useState<FormValues>(initialValues)
  const [result, setResult] = useState<DiabetesPrediction | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const { t, fmt } = useI18n()
  const d = t.diabetesDemo

  const errors = Object.fromEntries(FIELDS.map((spec) => [spec.key, validateField(spec, values[spec.key], d)])) as Record<
    Field,
    string | null
  >
  const valid = FIELDS.every(({ key }) => errors[key] === null)

  async function runPrediction(event: React.FormEvent) {
    event.preventDefault()
    if (!valid) return
    setLoading(true)
    setError('')
    setResult(null)
    try {
      setResult(await api.predictDiabetes(toInput(values)))
    } catch (err) {
      setError(err instanceof Error ? err.message : d.failed)
    } finally {
      setLoading(false)
    }
  }

  return (
    <section className="mt-12 rounded-2xl border border-line bg-surface p-4 sm:p-6" aria-labelledby="diabetes-demo-title">
      <h2 id="diabetes-demo-title" className="mb-2 font-display text-2xl font-semibold tracking-tight">
        {d.title}
      </h2>

      <p className="mb-2 text-sm">{d.intro}</p>
      <p className="mb-6 text-xs text-muted">{d.caveat}</p>

      <form onSubmit={runPrediction} noValidate>
        <div className="grid gap-4 sm:grid-cols-2">
          {FIELDS.map((spec) => {
            const fieldError = errors[spec.key]
            const errorId = `${spec.key}-error`
            return (
              <label key={spec.key} className="flex flex-col gap-1">
                <span className="text-sm font-medium">{d.fields[spec.key]}</span>
                <input
                  type="number"
                  inputMode="decimal"
                  step={spec.integer ? 1 : 'any'}
                  min={spec.min}
                  max={spec.max}
                  name={spec.key}
                  value={values[spec.key]}
                  aria-invalid={fieldError !== null}
                  aria-describedby={fieldError ? errorId : undefined}
                  className="rounded-lg border p-2 aria-invalid:border-danger"
                  onChange={(event) => {
                    const next = event.target.value
                    setValues((previous) => ({ ...previous, [spec.key]: next }))
                  }}
                />
                {fieldError && (
                  <span id={errorId} className="text-xs text-danger">
                    {fieldError}
                  </span>
                )}
              </label>
            )
          })}
        </div>

        <button
          type="submit"
          disabled={loading || !valid}
          className="mt-6 rounded-xl bg-accent px-6 py-3 font-medium text-surface disabled:opacity-50"
        >
          {loading ? d.running : d.run}
        </button>
      </form>

      {error && (
        <p role="alert" className="mt-4 text-danger">
          {translateServer(error, t)}
        </p>
      )}

      {result && (
        <div className="mt-6 rounded-xl border border-line p-5" aria-live="polite">
          <h3 className="text-xl font-bold">{d.outputTitle}</h3>

          <p className="mt-3">
            {d.predictedClass} <strong>{result.predicted_class}</strong>{' '}
            <span className="text-sm">
              (Pima <code>Outcome</code> {d.outcomeLabel})
            </span>
          </p>

          <p>
            {d.score} <strong>{fmt.num(result.positive_class_score, 2)}</strong>{' '}
            <span className="text-sm">{d.scoreNote}</span>
          </p>

          <p className="mt-2 text-sm">
            {d.model} {result.model_name} ({result.model_version})
          </p>

          <p className="mt-4 text-sm text-danger">{translateServer(result.disclaimer, t)}</p>
        </div>
      )}
    </section>
  )
}
