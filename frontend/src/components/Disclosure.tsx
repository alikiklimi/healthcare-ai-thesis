import { AnimatePresence, m } from 'motion/react'
import { type ReactNode, useState } from 'react'
import { useI18n } from '../i18n/core'
import { usePrefersReducedMotion } from '../motion/reducedMotion'

/**
 * "Show details": a button that opens a region below it. Starts closed. The button's name says
 * what is inside, because the content is not in the page while closed.
 */
export function Disclosure({ label, children, id }: { label: string; children: ReactNode; id: string }) {
  const { t } = useI18n()
  const reduced = usePrefersReducedMotion()
  const [open, setOpen] = useState(false)
  const action = open ? t.details.hide : t.details.show
  return (
    <div className="mt-6">
      <button
        type="button"
        aria-expanded={open}
        aria-controls={id}
        aria-label={`${action}: ${label}`}
        onClick={() => setOpen((o) => !o)}
        className="group inline-flex items-center gap-2 rounded-full border border-line bg-surface px-4 py-2 font-mono text-xs text-ink transition-colors duration-150 hover:border-ink"
      >
        <svg aria-hidden viewBox="0 0 12 12" className={`size-3 transition-transform duration-200 ${open ? 'rotate-90' : ''}`}>
          <path d="M4 2l4 4-4 4" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
        <span>
          {action} · {label}
        </span>
      </button>
      {/* The controlled element always exists (hidden while closed); its content mounts and animates. */}
      <div id={id} role="region" aria-label={label} hidden={!open}>
      <AnimatePresence initial={false}>
        {open && (
          <m.div
            className="overflow-hidden"
            initial={reduced ? false : { height: 0, opacity: 0 }}
            animate={{ height: 'auto', opacity: 1 }}
            exit={reduced ? { opacity: 0, transition: { duration: 0 } } : { height: 0, opacity: 0 }}
            transition={{ duration: 0.3, ease: 'easeOut' }}
          >
            <div className="pt-4">{children}</div>
          </m.div>
        )}
      </AnimatePresence>
      </div>
    </div>
  )
}
