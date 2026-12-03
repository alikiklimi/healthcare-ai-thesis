import { m } from 'motion/react'
import { useI18n } from '../i18n/core'
import { usePrefersReducedMotion } from '../motion/reducedMotion'

/** The model's 0–1 score as a number and a bar. It is a score, not a probability: `label` says so. */
export function ScoreBar({ score, label }: { score: number; label: string }) {
  const { fmt } = useI18n()
  const reduced = usePrefersReducedMotion()
  const value = Math.min(1, Math.max(0, score))
  const width = `${value * 100}%`
  const fill = 'h-full origin-left rounded-full bg-topic-green'
  return (
    <div role="meter" aria-valuemin={0} aria-valuemax={1} aria-valuenow={value} aria-valuetext={`${fmt.num(score, 2)} ${label}`} aria-label={label}>
      <p className="chunky text-5xl tabular-nums">{fmt.num(score, 2)}</p>
      <div className="mt-3 h-3 overflow-hidden rounded-full bg-sunken">
        {reduced ? (
          <div data-score-fill className={fill} style={{ width }} />
        ) : (
          <m.div
            data-score-fill
            className={fill}
            style={{ width }}
            initial={{ scaleX: 0 }}
            animate={{ scaleX: 1 }}
            transition={{ duration: 0.7, ease: [0.2, 0.9, 0.2, 1] }}
          />
        )}
      </div>
      <p className="mt-2 font-mono text-xs text-muted">{label}</p>
    </div>
  )
}
