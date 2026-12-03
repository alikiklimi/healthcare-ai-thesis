import { animate, useInView } from 'motion/react'
import { useEffect, useRef, useState } from 'react'
import { usePrefersReducedMotion } from './reducedMotion'

/**
 * Counts from 0 to `value` the first time it is seen. Screen readers always get the final value;
 * every animated frame is rounded and formatted like the final one (e.g. Greek "10.015").
 */
export function CountUp({ value, format, className }: { value: number; format: (n: number) => string; className?: string }) {
  const reduced = usePrefersReducedMotion()
  const ref = useRef<HTMLSpanElement>(null)
  const inView = useInView(ref, { once: true, amount: 0.5 })
  const [shownValue, setShownValue] = useState(0)

  useEffect(() => {
    if (reduced || !inView) return
    const controls = animate(0, value, { duration: 1.2, ease: 'easeOut', onUpdate: (v) => setShownValue(Math.round(v)) })
    return () => controls.stop()
  }, [reduced, inView, value])

  return (
    <span ref={ref} className={className}>
      <span aria-hidden="true">{format(reduced ? value : shownValue)}</span>
      <span className="sr-only">{format(value)}</span>
    </span>
  )
}
