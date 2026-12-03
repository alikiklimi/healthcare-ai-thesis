import { m } from 'motion/react'
import { type ReactNode, useEffect, useState } from 'react'
import { usePrefersReducedMotion } from './reducedMotion'

const TAGS = { div: m.div, section: m.section, li: m.li } as const
const PLAIN = { div: 'div', section: 'section', li: 'li' } as const
/** If the element is never reported in view (no IntersectionObserver, printing, odd layouts), show it anyway. */
export const REVEAL_FALLBACK_MS = 1500

type Props = {
  children: ReactNode
  as?: keyof typeof TAGS
  delay?: number
  className?: string
} & Record<`aria-${string}` | 'id', string | undefined>

/** Fades in and rises a little the first time it scrolls into view. Plain markup under reduced motion. */
export function Reveal({ children, as = 'div', delay = 0, className, ...rest }: Partial<Props> & { children: ReactNode }) {
  const reduced = usePrefersReducedMotion()
  const [shown, setShown] = useState(false)

  useEffect(() => {
    if (reduced || shown) return
    const timer = window.setTimeout(() => setShown(true), REVEAL_FALLBACK_MS)
    return () => window.clearTimeout(timer)
  }, [reduced, shown])

  if (reduced) {
    const Plain = PLAIN[as]
    return (
      <Plain className={className} data-revealed="true" {...rest}>
        {children}
      </Plain>
    )
  }
  const Tag = TAGS[as]
  return (
    <Tag
      className={className}
      data-revealed={shown ? 'true' : 'false'}
      initial={{ opacity: 0, y: 12 }}
      animate={shown ? { opacity: 1, y: 0 } : undefined}
      transition={{ duration: 0.5, ease: 'easeOut', delay }}
      viewport={{ once: true, amount: 0.2 }}
      onViewportEnter={() => setShown(true)}
      {...rest}
    >
      {children}
    </Tag>
  )
}
