import { useState } from 'react'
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

  const errors = Object.fromEntries(FIELDS.map((spec) => [spec.key, validateField(spec, values[spec.key])])) as Record<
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
      setError(err instanceof Error ? err.message : 'Prediction failed')
    } finally {
      setLoading(false)
    }
  }

  return (
    <section className="mt-12 rounded-2xl border border-line p-6" aria-labelledby="diabetes-demo-title">
      <h2 id="diabetes-demo-title" className="mb-2 text-2xl font-bold">
        Diabetes model demo (D5 Pima model)
      </h2>

      <p className="mb-2 text-sm">
        The formal Pima logistic regression from the final evaluation (D5), fitted on development rows only. Not a
        diagnosis and not for medical use.
      </p>
      <p className="mb-6 text-xs text-muted">
        Pima results are not confirmatory: its test rows were seen in an earlier proof of concept (Experiment 0). The
        model was trained with balanced class weights, so its score is not a probability.
      </p>

      <form onSubmit={runPrediction} noValidate>
        <div className="grid gap-4 sm:grid-cols-2">
          {FIELDS.map((spec) => {
            const fieldError = errors[spec.key]
            const errorId = `${spec.key}-error`
            return (
              <label key={spec.key} className="flex flex-col gap-1">
                <span className="text-sm font-medium">{spec.label}</span>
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
          {loading ? 'Running…' : 'Run research model'}
        </button>
      </form>

      {error && (
        <p role="alert" className="mt-4 text-danger">
          {error}
        </p>
      )}

      {result && (
        <div className="mt-6 rounded-xl border border-line p-5" aria-live="polite">
          <h3 className="text-xl font-bold">Research model output</h3>

          <p className="mt-3">
            Predicted dataset class: <strong>{result.predicted_class}</strong>{' '}
            <span className="text-sm">(Pima <code>Outcome</code> label)</span>
          </p>

          <p>
            Model score: <strong>{result.positive_class_score.toFixed(2)}</strong>{' '}
            <span className="text-sm">(0–1, uncalibrated; not a probability or a risk estimate)</span>
          </p>

          <p className="mt-2 text-sm">
            Model: {result.model_name} ({result.model_version})
          </p>

          <p className="mt-4 text-sm text-danger">{result.disclaimer}</p>
        </div>
      )}
    </section>
  )
}
