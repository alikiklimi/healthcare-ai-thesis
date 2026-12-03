import { LazyMotion, MotionConfig } from 'motion/react'
import type { ReactNode } from 'react'

/**
 * Loads Motion's animation features once, in their own chunk after the first paint, (components use the small `m.*` elements) and makes every
 * animation follow the visitor's "reduce motion" setting.
 */
const loadFeatures = () => import('./features').then((mod) => mod.default)

export function MotionRoot({ children }: { children: ReactNode }) {
  return (
    <LazyMotion features={loadFeatures} strict>
      <MotionConfig reducedMotion="user">{children}</MotionConfig>
    </LazyMotion>
  )
}
