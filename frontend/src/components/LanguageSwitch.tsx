import { DICTIONARIES, LANGS, useI18n } from '../i18n/core'

/**
 * Two toggle buttons. Each shows its language's own name in that language (so the visible text is the
 * accessible name, WCAG 2.5.3, and screen readers pronounce it correctly).
 */
export function LanguageSwitch() {
  const { lang, setLang, t } = useI18n()
  return (
    <div role="group" aria-label={t.switchLabel} className="inline-flex rounded-full border border-line bg-surface p-0.5 text-xs font-medium">
      {LANGS.map((l) => (
        <button
          key={l}
          type="button"
          lang={l}
          aria-pressed={l === lang}
          onClick={() => setLang(l)}
          className="rounded-full px-2.5 py-1 text-muted aria-pressed:bg-accent aria-pressed:text-surface"
        >
          {DICTIONARIES[l].langName}
        </button>
      ))}
    </div>
  )
}
