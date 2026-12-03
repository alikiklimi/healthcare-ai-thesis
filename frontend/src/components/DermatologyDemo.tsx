import { useEffect, useRef, useState } from 'react'
import { useI18n } from '../i18n/core'
import { translateServer } from '../i18n/server'
import { api, isStaticDemo } from '../lib/api'
import { ACCEPTED_IMAGE_TYPES, validateImageFile } from '../lib/imageUpload'
import type { DermatologyAnalysis } from '../lib/types'
import { DropZone } from './DropZone'

export function DermatologyDemo() {
  const [file, setFile] = useState<File | null>(null)
  const [previewUrl, setPreviewUrl] = useState<string | null>(null)
  // Kept as the rejected file's type/size so the message follows a language switch.
  const [rejected, setRejected] = useState<Pick<File, 'type' | 'size'> | null>(null)
  const [result, setResult] = useState<DermatologyAnalysis | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const previewRef = useRef<string | null>(null)
  const staticDemo = isStaticDemo()
  const { t, fmt } = useI18n()
  const d = t.dermatology
  const fileError = rejected ? (validateImageFile(rejected, d) ?? '') : ''

  // The preview is a local object URL; release it when replaced or when the component unmounts.
  function replacePreview(next: string | null) {
    if (previewRef.current) URL.revokeObjectURL(previewRef.current)
    previewRef.current = next
    setPreviewUrl(next)
  }
  useEffect(() => () => {
    if (previewRef.current) URL.revokeObjectURL(previewRef.current)
  }, [])

  // The file picker and the drop zone both come here, so validation and errors are identical.
  function useFile(chosen: File | null) {
    setResult(null)
    setError('')
    const problem = chosen ? validateImageFile(chosen, d) : null
    setRejected(chosen && problem ? { type: chosen.type, size: chosen.size } : null)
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
      setError(err instanceof Error ? err.message : d.failed)
    } finally {
      setLoading(false)
    }
  }

  return (
    <section className="mt-10 rounded-[18px] border border-line bg-surface p-5 sm:p-8" aria-labelledby="dermatology-demo-title">
      <h2 id="dermatology-demo-title" className="mb-2 font-display text-2xl font-semibold tracking-tight">
        {d.title}
      </h2>

      <p className="mb-2 text-sm">{d.intro}</p>
      <p className="mb-6 text-sm">
        {d.privacyBefore} <strong>{d.privacyStrong}</strong>
        {d.privacyAfter}
      </p>

      {staticDemo && (
        <p className="mb-4 rounded-xl border border-line bg-surface p-4 text-sm text-muted">
          {d.staticNote}
        </p>
      )}

      <form onSubmit={analyze} noValidate>
        <DropZone
          onFile={useFile}
          disabled={staticDemo}
          invalid={fileError !== ''}
          describedBy={fileError ? 'dermatology-file-error' : undefined}
          accept={ACCEPTED_IMAGE_TYPES.join(',')}
          title={d.dropTitle}
          hint={d.fileLabel}
        />
        {fileError && (
          <p id="dermatology-file-error" className="mt-1 text-xs text-danger">
            {fileError}
          </p>
        )}

        {previewUrl && (
          <img
            src={previewUrl}
            alt={d.preview}
            className="mt-4 max-h-64 rounded-lg border border-line object-contain"
          />
        )}

        <button
          type="submit"
          disabled={staticDemo || loading || !file}
          className="mt-6 rounded-full border-2 border-on-topic bg-topic-yellow px-6 py-2.5 font-medium text-on-topic shadow-[3px_3px_0_var(--color-on-topic)] transition-transform duration-150 motion-safe:hover:-translate-y-0.5 motion-safe:active:translate-y-0.5 disabled:opacity-50 disabled:shadow-none"
        >
          {loading ? d.checking : d.check}
        </button>
      </form>

      {error && (
        <p role="alert" className="mt-4 text-danger">
          {translateServer(error, t)}
        </p>
      )}

      {result && (
        <div className="mt-6 rounded-[18px] border border-line bg-canvas p-5" aria-live="polite">
          <h3 className="text-xl font-bold">{d.outputTitle}</h3>
          <p className="mt-3">
            {d.accepted(result.image.media_type, fmt.int(result.image.width), fmt.int(result.image.height))}{' '}
            <strong>{result.image_retained ? d.yes : d.no}</strong>.
          </p>
          <p className="mt-2">{translateServer(result.message, t)}</p>
          <p className="mt-2 text-sm">
            {d.model} {translateServer(result.model.name, t)} ({result.model.version})
          </p>
          <p className="mt-4 text-sm text-danger">{translateServer(result.disclaimer, t)}</p>
        </div>
      )}
    </section>
  )
}
