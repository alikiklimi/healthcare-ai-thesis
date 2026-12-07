import { useEffect, useRef, useState } from 'react'
import { useI18n } from '../i18n/core'
import { primaryPill } from './buttons'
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
  const outputRef = useRef<HTMLHeadingElement>(null)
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
  // Keyboard and screen-reader users land on the result instead of the top of the page.
  useEffect(() => {
    if (result) outputRef.current?.focus()
  }, [result])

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
    if (!file || loading) return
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
        {staticDemo ? (
          <>
            {d.privacyStaticBefore} <strong>{d.privacyStaticStrong}</strong>
            {d.privacyStaticAfter}
          </>
        ) : (
          <>
            {d.privacyBefore} <strong>{d.privacyStrong}</strong>
            {d.privacyAfter}
          </>
        )}
      </p>

      <form onSubmit={analyze} noValidate>
        <DropZone
          onFile={useFile}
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
          // While checking, the button stays focusable (aria-disabled), so keyboard focus is not lost.
          disabled={!file}
          aria-disabled={loading || undefined}
          className={`mt-6 ${primaryPill}`}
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
        <div className="mt-6 rounded-[18px] border border-line bg-canvas p-5">
          <h3 ref={outputRef} tabIndex={-1} className="text-xl font-bold focus:outline-none">
            {d.outputTitle}
          </h3>
          <p className="mt-3">
            {d.accepted(result.image.media_type, fmt.int(result.image.width), fmt.int(result.image.height))}{' '}
            <strong>{result.image_retained ? d.yes : d.no}</strong>.
          </p>
          <p className="mt-2">{translateServer(result.message, t)}</p>
          {!result.model.is_placeholder && result.class_scores.length > 0 && (
            <ModelScores result={result} />
          )}
          <p className="mt-2 text-sm">
            {d.model} {translateServer(result.model.name, t)} ({result.model.version})
          </p>
          <p className="mt-4 text-sm text-danger">{translateServer(result.disclaimer, t)}</p>
        </div>
      )}
    </section>
  )
}

/** The 7 class scores, highest first. Plain numbers in a table: no bars or percentages that would read as risk. */
function ModelScores({ result }: { result: DermatologyAnalysis }) {
  const { t, fmt } = useI18n()
  const d = t.dermatology
  const name = (code: string) => `${d.classNames[code] ?? code} (${code})`
  const order = (code: string) => result.labels.indexOf(code)
  const sorted = [...result.class_scores].sort((a, b) => b.score - a.score || order(a.label) - order(b.label))
  return (
    <div className="mt-4">
      {result.predicted_class && (
        <p>
          {d.highest} <strong>{name(result.predicted_class)}</strong>
        </p>
      )}
      <table className="mt-3 w-full max-w-xl text-sm">
        <caption className="mb-2 text-left text-muted">{d.scoresCaption}</caption>
        <thead>
          <tr>
            <th scope="col" className="pb-1 text-left font-semibold">{d.scoreClass}</th>
            <th scope="col" className="pb-1 text-right font-semibold">{d.scoreValue}</th>
          </tr>
        </thead>
        <tbody>
          {sorted.map((s) => (
            <tr key={s.label} className="border-t border-line">
              <th scope="row" className="py-1 pr-4 text-left font-normal">{name(s.label)}</th>
              <td className="py-1 text-right tabular-nums">{fmt.num(s.score, 3)}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="mt-2 text-sm text-muted">{d.anyImage}</p>
    </div>
  )
}
