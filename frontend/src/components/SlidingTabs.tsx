import { m } from 'motion/react'
import { usePrefersReducedMotion } from '../motion/reducedMotion'

const cls = 'pointer-events-none absolute inset-0 -z-10 rounded-full bg-ink'

/** Background pill inside the selected tab; slides between tabs that share the same `id`. */
export function SlidingIndicator({ id }: { id: string }) {
  const reduced = usePrefersReducedMotion()
  if (reduced) return <span aria-hidden data-tab-indicator className={cls} />
  return <m.span aria-hidden data-tab-indicator layoutId={id} className={cls} transition={{ type: 'spring', stiffness: 420, damping: 34 }} />
}
