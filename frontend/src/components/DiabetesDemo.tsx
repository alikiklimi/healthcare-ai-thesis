import { useState } from 'react'

type DiabetesInput = {
  Pregnancies: number
  Glucose: number
  BloodPressure: number
  SkinThickness: number
  Insulin: number
  BMI: number
  DiabetesPedigreeFunction: number
  Age: number
}

type PredictionResult = {
  predicted_class: number
  positive_class_score: number
  model_name: string
  model_version: string
  disclaimer: string
}

const initialValues: DiabetesInput = {
  Pregnancies: 2,
  Glucose: 135,
  BloodPressure: 78,
  SkinThickness: 25,
  Insulin: 110,
  BMI: 28.5,
  DiabetesPedigreeFunction: 0.45,
  Age: 35,
}

export function DiabetesDemo() {
  const [values, setValues] = useState(initialValues)
  const [result, setResult] = useState<PredictionResult | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  async function runPrediction() {
    setLoading(true)
    setError('')
    setResult(null)

    try {
      const response = await fetch(
        '/api/v1/diabetes/predict',
        {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
          },
          body: JSON.stringify(values),
        }
      )

      if (!response.ok) {
        throw new Error(`API error: ${response.status}`)
      }

      const data: PredictionResult = await response.json()

      setResult(data)
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : 'Prediction failed'
      )
    } finally {
      setLoading(false)
    }
  }

  return (
    <section className="mt-12 rounded-2xl border p-6">
      <h2 className="mb-2 text-2xl font-bold">
        🧠 Diabetes AI Demo
      </h2>

      <p className="mb-6 text-sm">
        Experimental classification using the Pima dataset.
        For educational research only.
      </p>

      <div className="grid gap-4 sm:grid-cols-2">
        {Object.entries(values).map(([key, value]) => (
          <label key={key} className="flex flex-col gap-1">
            <span className="text-sm font-medium">
              {key}
            </span>

            <input
              type="number"
              step="any"
              value={value}
              className="rounded-lg border p-2"
              onChange={(event) => {
                setValues((previous) => ({
                  ...previous,
                  [key]: Number(event.target.value),
                }))
              }}
            />
          </label>
        ))}
      </div>

      <button
        type="button"
        onClick={runPrediction}
        disabled={loading}
        className="mt-6 rounded-xl bg-blue-600 px-6 py-3 text-white disabled:opacity-50"
      >
        {loading ? 'Analyzing...' : '🔮 Run AI Prediction'}
      </button>

      {error && (
        <p role="alert" className="mt-4 text-red-600">
          {error}
        </p>
      )}

      {result && (
        <div className="mt-6 rounded-xl border p-5">
          <h3 className="text-xl font-bold">
            ✨ AI Research Result
          </h3>

          <p className="mt-3">
            Predicted dataset class:{' '}
            <strong>{result.predicted_class}</strong>
          </p>

          <p>
            Positive-class model score:{' '}
            <strong>
              {(result.positive_class_score * 100).toFixed(1)}%
            </strong>
          </p>

          <p className="mt-2 text-sm">
            Model: {result.model_name} ({result.model_version})
          </p>

          <p className="mt-4 text-sm text-red-600">
            {result.disclaimer}
          </p>
        </div>
      )}
    </section>
  )
}