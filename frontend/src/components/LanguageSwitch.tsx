import { DICTIONARIES, LANGS, useI18n } from '../i18n/core'

/**
 * Compact ΕΛ / EN toggle. The visible short code starts the accessible name and the full language
 * name follows for screen readers ("ΕΛ Ελληνικά"), which satisfies WCAG 2.5.3 (label in name).
 */
export function LanguageSwitch() {
  const { lang, setLang, t } = useI18n()
  return (
    <div role="group" aria-label={t.switchLabel} className="inline-flex items-center gap-0.5 font-mono text-xs">
      {LANGS.map((l, i) => (
        <span key={l} className="inline-flex items-center gap-0.5">
          {i > 0 && <span aria-hidden="true" className="text-muted">/</span>}
          <button
            type="button"
            lang={l}
            aria-pressed={l === lang}
            onClick={() => setLang(l)}
            className="rounded px-1.5 py-1 text-muted transition-colors hover:text-ink aria-pressed:font-semibold aria-pressed:text-ink"
          >
            {DICTIONARIES[l].langShort}
            <span className="sr-only"> {DICTIONARIES[l].langName}</span>
          </button>
        </span>
      ))}
    </div>
  )
}
