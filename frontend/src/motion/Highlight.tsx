import { m } from 'motion/react'
import type { ReactNode } from 'react'
import { usePrefersReducedMotion } from './reducedMotion'

export type TopicColor = 'yellow' | 'green' | 'salmon' | 'blue' | 'pink'

const BG: Record<TopicColor, string> = {
  yellow: 'bg-topic-yellow',
  green: 'bg-topic-green',
  salmon: 'bg-topic-salmon',
  blue: 'bg-topic-blue',
  pink: 'bg-topic-pink',
}

/** A word in the chunky style on a highlighter block that wipes in from the left. Text stays dark ink in both themes. */
export function Highlight({ children, color, className = '' }: { children: ReactNode; color: TopicColor; className?: string }) {
  const reduced = usePrefersReducedMotion()
  const block = `absolute inset-x-0 top-[8%] bottom-[4%] -z-10 ${BG[color]}`
  return (
    <span className={`chunky relative isolate inline-block px-1.5 text-on-topic ${className}`}>
      {reduced ? (
        <span aria-hidden="true" data-highlight-block className={block} />
      ) : (
        <m.span
          aria-hidden="true"
          data-highlight-block
          className={`${block} origin-left`}
          initial={{ scaleX: 0 }}
          animate={{ scaleX: 1 }}
          transition={{ duration: 0.7, delay: 0.4, ease: [0.2, 0.9, 0.2, 1] }}
        />
      )}
      {children}
    </span>
  )
}
