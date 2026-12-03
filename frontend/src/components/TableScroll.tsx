import type { ReactNode } from 'react'
import { useI18n } from '../i18n/core'

/**
 * Wide tables scroll sideways inside this box on narrow screens instead of widening the page.
 * The box is focusable (keyboard users can scroll it with the arrow keys) and named after the table.
 */
export function TableScroll({ label, className = '', children }: { label: string; className?: string; children: ReactNode }) {
  const { t } = useI18n()
  return (
    <div className={className}>
      <div
        role="region"
        aria-label={label}
        tabIndex={0}
        className="overflow-x-auto rounded-md focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent"
      >
        {children}
      </div>
      <p aria-hidden className="mt-1 text-xs text-muted sm:hidden">
        {t.tableScrollHint}
      </p>
    </div>
  )
}
