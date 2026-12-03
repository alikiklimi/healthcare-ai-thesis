import { useEffect, useRef, useState } from 'react'
import { api, isStaticDemo } from '../lib/api'
import { ACCEPTED_IMAGE_TYPES, validateImageFile } from '../lib/imageUpload'
import type { DermatologyAnalysis } from '../lib/types'

export function DermatologyDemo() {
  const [file, setFile] = useState<File | null>(null)
  const [previewUrl, setPreviewUrl] = useState<string | null>(null)
  const [fileError, setFileError] = useState('')
  const [result, setResult] = useState<DermatologyAnalysis | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const previewRef = useRef<string | null>(null)
  const staticDemo = isStaticDemo()

  // The preview is a local object URL; release it when replaced or when the component unmounts.
  function replacePreview(next: string | null) {
    if (previewRef.current) URL.revokeObjectURL(previewRef.current)
    previewRef.current = next
    setPreviewUrl(next)
  }
  useEffect(() => () => {
    if (previewRef.current) URL.revokeObjectURL(previewRef.current)
  }, [])

  function chooseFile(event: React.ChangeEvent<HTMLInputElement>) {
    const chosen = event.target.files?.[0] ?? null
    setResult(null)
    setError('')
    const problem = chosen ? validateImageFile(chosen) : null
    setFileError(problem ?? '')
    if (!chosen || problem) {
      setFile(null)
      replacePreview(null)
      return
    }
    setFile(chosen)
    replacePreview(URL.createObjectURL(chosen))
  }

  async function analyze(event: React.FormEvent) {
    event.preventDefault()
    if (!file) return
    setLoading(true)
    setError('')
    setResult(null)
    try {
      setResult(await api.analyzeSkinImage(file))
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Analysis failed')
    } finally {
      setLoading(false)
    }
  }

  return (
    <section className="mt-12 rounded-2xl border border-line p-6" aria-labelledby="dermatology-demo-title">
      <h2 id="dermatology-demo-title" className="mb-2 text-2xl font-bold">
        Dermoscopic image demo (skeleton)
      </h2>

      <p className="mb-2 text-sm">
        Upload pipeline for the dermatology research module. No trained model is connected yet, so the backend only
        validates the image and returns a placeholder response. Not a diagnosis and not for medical use.
      </p>
      <p className="mb-6 text-sm">
        The image is sent to the research backend for this one request and is <strong>not stored</strong>. Please do
        not upload photos that show a face or anything else that could identify a person.
      </p>

      {staticDemo && (
        <p className="mb-4 rounded-xl border border-line bg-surface p-4 text-sm text-muted">
          Image analysis needs the research backend and is not available in this static demo.
        </p>
      )}

      <form onSubmit={analyze} noValidate>
        <label className="flex flex-col gap-1">
          <span className="text-sm font-medium">Image (JPEG or PNG, up to 5 MB)</span>
          <input
            type="file"
            accept={ACCEPTED_IMAGE_TYPES.join(',')}
            disabled={staticDemo}
            aria-invalid={fileError !== ''}
            aria-describedby={fileError ? 'dermatology-file-error' : undefined}
            onChange={chooseFile}
            className="text-sm"
          />
        </label>
        {fileError && (
          <p id="dermatology-file-error" className="mt-1 text-xs text-danger">
            {fileError}
          </p>
        )}

        {previewUrl && (
          <img
            src={previewUrl}
            alt="Preview of the selected image (shown locally in your browser)"
            className="mt-4 max-h-64 rounded-lg border border-line object-contain"
          />
        )}

        <button
          type="submit"
          disabled={staticDemo || loading || !file}
          className="mt-6 rounded-xl bg-accent px-6 py-3 font-medium text-surface disabled:opacity-50"
        >
          {loading ? 'Checking…' : 'Check image'}
        </button>
      </form>

      {error && (
        <p role="alert" className="mt-4 text-danger">
          {error}
        </p>
      )}

      {result && (
        <div className="mt-6 rounded-xl border border-line p-5" aria-live="polite">
          <h3 className="text-xl font-bold">Research pipeline output</h3>
          <p className="mt-3">
            Image accepted: {result.image.media_type}, {result.image.width}×{result.image.height} px. Stored on the
            server: <strong>{result.image_retained ? 'yes' : 'no'}</strong>.
          </p>
          <p className="mt-2">{result.message}</p>
          <p className="mt-2 text-sm">
            Model: {result.model.name} ({result.model.version})
          </p>
          <p className="mt-4 text-sm text-danger">{result.disclaimer}</p>
        </div>
      )}
    </section>
  )
}
