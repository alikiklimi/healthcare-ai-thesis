import { useInView } from 'motion/react'
import { type RefObject, useEffect, useState } from 'react'
import { usePrefersReducedMotion } from '../../motion/reducedMotion'

/** How long the entrance takes once it starts; after this the chart counts as drawn. */
export const CHART_ENTRANCE_MS = 1300
/** If the chart is never reported in view, draw it anyway. */
const FALLBACK_MS = 1500

/**
 * Charts draw in the first time they are seen. `animate` says whether to use the motion
 * elements at all (false under reduced motion); `shown` starts the entrance; `drawn` marks the end.
 */
export function useChartEntrance(ref: RefObject<Element | null>) {
  const reduced = usePrefersReducedMotion()
  const inView = useInView(ref, { once: true, amount: 0.3 })
  const [fallback, setFallback] = useState(false)
  const [finished, setFinished] = useState(false)
  const shown = inView || fallback

  useEffect(() => {
    if (reduced || shown) return
    const timer = window.setTimeout(() => setFallback(true), FALLBACK_MS)
    return () => window.clearTimeout(timer)
  }, [reduced, shown])

  useEffect(() => {
    if (reduced || !shown) return
    const timer = window.setTimeout(() => setFinished(true), CHART_ENTRANCE_MS)
    return () => window.clearTimeout(timer)
  }, [reduced, shown])

  return { animate: !reduced, shown, drawn: reduced || finished }
}
