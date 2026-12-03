import { m } from 'motion/react'
import { useEffect, useRef, useState } from 'react'
import { useI18n } from '../../i18n/core'
import { DEMO_DEFAULTS, FIELDS } from '../../lib/diabetesForm'
import { href } from '../../lib/router'
import { usePrefersReducedMotion } from '../../motion/reducedMotion'

const SHOWN = ['Glucose', 'BMI', 'Age', 'Insulin'] as const
const PILL_STAGGER = 0.15
const BAR_DELAY = PILL_STAGGER * (SHOWN.length + 1) + 0.2
const NOTE_DELAY = BAR_DELAY + 0.9
/** Avoid restarting the scene on every small mouse movement. */
const REPLAY_GAP_MS = 2500
/** Diagonal stripes in ink: an illustration, deliberately unlike the solid green bar of a real score. */
const hatch = 'bg-[repeating-linear-gradient(135deg,var(--color-muted)_0_4px,transparent_4px_9px)]'
const pillClass = 'rounded-full border border-line bg-sunken px-3 py-1 font-mono text-xs text-ink'

/**
 * A small staged scene of the diabetes demo: example values pop in, a bar fills, then a
 * "Not a diagnosis" note appears. The bar is an illustration only: it shows no number.
 */
export function ProductCard() {
  const { t, fmt } = useI18n()
  const c = t.home.card
  const reduced = usePrefersReducedMotion()
  const [run, setRun] = useState(0)
  const lastRun = useRef(0)
  // The first play starts on mount; count the gap from then.
  useEffect(() => {
    lastRun.current = Date.now()
  }, [])

  function replay() {
    if (reduced || Date.now() - lastRun.current < REPLAY_GAP_MS) return
    lastRun.current = Date.now()
    setRun((r) => r + 1)
  }

  const value = (raw: string) => fmt.num(Number(raw), raw.split('.')[1]?.length ?? 0)
  const pills = [
    ...SHOWN.map((key) => `${c.fields[key]} ${value(DEMO_DEFAULTS[key])}`),
    c.more(fmt.int(FIELDS.length - SHOWN.length)),
  ]

  return (
    <figure
      aria-labelledby="product-card-title"
      onMouseEnter={replay}
      onFocus={replay}
      className="relative rounded-[18px] border border-line bg-surface p-5 shadow-[0_18px_40px_-24px_rgba(43,20,26,0.35)] sm:p-6"
    >
      <figcaption id="product-card-title" className="flex items-center justify-between gap-3 font-mono text-xs text-muted">
        <span className="flex items-center gap-2">
          <span aria-hidden className="size-2.5 bg-topic-green" />
          {c.title}
        </span>
        <span>{c.research}</span>
      </figcaption>

      <ul className="mt-5 flex flex-wrap gap-2">
        {pills.map((text, i) =>
          reduced ? (
            <li key={text} className={pillClass}>
              {text}
            </li>
          ) : (
            <m.li
              key={`${run}-${text}`}
              className={pillClass}
              initial={{ opacity: 0, scale: 0.6, y: 6 }}
              animate={{ opacity: 1, scale: 1, y: 0 }}
              transition={{ type: 'spring', stiffness: 420, damping: 22, delay: 0.3 + i * PILL_STAGGER }}
            >
              {text}
            </m.li>
          ),
        )}
      </ul>

      <div className="mt-6">
        <div className="h-3 overflow-hidden rounded-full bg-sunken" aria-hidden>
          {reduced ? (
            <div data-card-bar data-illustration className={`h-full w-[60%] rounded-full ${hatch}`} />
          ) : (
            <m.div
              key={`bar-${run}`}
              data-card-bar
              data-illustration
              className={`h-full w-[60%] origin-left rounded-full ${hatch}`}
              initial={{ scaleX: 0 }}
              animate={{ scaleX: 1 }}
              transition={{ duration: 0.8, ease: [0.2, 0.9, 0.2, 1], delay: BAR_DELAY }}
            />
          )}
        </div>
        <p className="mt-2 font-mono text-xs text-muted">{c.scoreLabel}</p>
      </div>

      <div className="mt-5 flex flex-wrap items-center justify-between gap-3">
        {reduced ? (
          <p className="rounded-lg bg-ink px-3 py-1.5 text-sm font-medium text-canvas">⚠ {c.notDiagnosis}</p>
        ) : (
          <m.p
            key={`note-${run}`}
            className="rounded-lg bg-ink px-3 py-1.5 text-sm font-medium text-canvas"
            initial={{ opacity: 0, scale: 0.85, rotate: -3 }}
            animate={{ opacity: 1, scale: 1, rotate: 0 }}
            transition={{ type: 'spring', stiffness: 380, damping: 20, delay: NOTE_DELAY }}
          >
            ⚠ {c.notDiagnosis}
          </m.p>
        )}
        <a href={href('/diabetes')} className="text-xs text-muted underline decoration-line underline-offset-4 hover:text-ink hover:decoration-ink">
          {c.illustration}
        </a>
      </div>
    </figure>
  )
}
