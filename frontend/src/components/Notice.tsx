import { useI18n } from '../i18n/core'

/** The non-diagnostic notice. Shown on every page (the home page places it itself). */
export function Notice({ className = '' }: { className?: string }) {
  const { t } = useI18n()
  return (
    <aside aria-label={t.disclaimerLabel} className={`flex max-w-3xl flex-wrap items-baseline gap-x-3 gap-y-1 text-sm ${className}`}>
      <strong className="bg-topic-salmon px-2 py-0.5 font-mono text-xs font-medium text-on-topic">⚠ {t.disclaimerLead}</strong>
      <span className="text-muted">{t.disclaimer}</span>
    </aside>
  )
}
