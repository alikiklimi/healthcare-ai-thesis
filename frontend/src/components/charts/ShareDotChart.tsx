import { m } from 'motion/react'
import { useId, useRef, useState } from 'react'
import { useChartEntrance } from './useChartEntrance'
import { useI18n } from '../../i18n/core'
import type { Band } from '../../lib/analytics'

const W = 480
const ROW = 26
const M = { top: 20, right: 16, bottom: 26, left: 72 }

/**
 * Share with its 95% interval per band (dot + whisker), one row per band. A hairline marks the
 * share over all rows. Suppressed bands are named, never drawn. Hover or focus a row for details.
 */
export function ShareDotChart({ title, bands, overall, note }: { title: string; bands: Band[]; overall: number; note: string }) {
  const [active, setActive] = useState<number | null>(null)
  const { t, fmt } = useI18n()
  const a = t.analytics
  const pct = fmt.pct
  const titleId = useId()
  const ref = useRef<HTMLElement>(null)
  const entrance = useChartEntrance(ref)
  const H = M.top + bands.length * ROW + M.bottom
  const maxHi = Math.max(overall, ...bands.map((b) => (b.suppressed ? 0 : b.hi)))
  const xMax = Math.min(1, Math.ceil(maxHi * 10 + 0.5) / 10)
  const sx = (v: number) => M.left + (v / xMax) * (W - M.left - M.right)
  const ticks = [0, xMax / 2, xMax]
  const rowY = (i: number) => M.top + i * ROW + ROW / 2

  const active_ = active === null ? null : bands[active]
  return (
    <figure ref={ref} data-chart-drawn={entrance.drawn || undefined} className="relative m-0">
      <figcaption id={titleId} className="text-sm font-semibold">
        {title}
      </figcaption>
      <svg viewBox={`0 0 ${W} ${H}`} className="mt-1 w-full" role="group" aria-labelledby={titleId}>
        {ticks.map((v) => (
          <g key={v}>
            <line x1={sx(v)} x2={sx(v)} y1={M.top - 4} y2={H - M.bottom} className="stroke-line" strokeWidth={1} />
            <text x={sx(v)} y={H - 8} textAnchor="middle" className="fill-muted text-[11px] tabular-nums">
              {pct(v, 0)}
            </text>
          </g>
        ))}
        <line x1={sx(overall)} x2={sx(overall)} y1={M.top - 8} y2={H - M.bottom} className="stroke-muted" strokeWidth={1} />
        <text x={sx(overall)} y={M.top - 10} textAnchor="middle" className="fill-muted text-[10px]">
          {a.allRows(pct(overall))}
        </text>
        {bands.map((b, i) => {
          const y = rowY(i)
          const label = b.suppressed
            ? a.suppressedLabel(b.band)
            : a.bandLabel(b.band, pct(b.share), fmt.int(b.n), pct(b.lo), pct(b.hi))
          return (
            <g
              key={b.band}
              tabIndex={0}
              role="img"
              aria-label={label}
              className="outline-none focus-visible:[&>rect]:fill-sunken"
              onPointerEnter={() => setActive(i)}
              onPointerLeave={() => setActive(null)}
              onFocus={() => setActive(i)}
              onBlur={() => setActive(null)}
            >
              <rect x={0} y={y - ROW / 2} width={W} height={ROW} fill={active === i ? 'var(--color-sunken)' : 'transparent'} />
              <text x={M.left - 10} y={y} dy="0.32em" textAnchor="end" className="fill-ink text-[11px] tabular-nums">
                {b.band}
              </text>
              {b.suppressed ? (
                <text x={M.left + 4} y={y} dy="0.32em" className="fill-muted text-[11px] italic">
                  {a.suppressedShort}
                </text>
              ) : (
                entrance.animate ? (
                  <>
                    {/* The interval grows outwards from the dot: two halves, each drawn from the share. */}
                    {[b.lo, b.hi].map((end) => (
                      <m.line
                        key={end}
                        x1={sx(b.share)}
                        x2={sx(end)}
                        y1={y}
                        y2={y}
                        stroke="var(--color-series-1)"
                        strokeWidth={2}
                        strokeLinecap="round"
                        initial={{ pathLength: 0 }}
                        animate={{ pathLength: entrance.shown ? 1 : 0 }}
                        transition={{ duration: 0.5, ease: 'easeOut', delay: 0.15 + i * 0.06 }}
                      />
                    ))}
                    <m.circle
                      cx={sx(b.share)}
                      cy={y}
                      fill="var(--color-series-1)"
                      stroke="var(--color-surface)"
                      strokeWidth={2}
                      initial={{ r: 0 }}
                      animate={{ r: entrance.shown ? 4 : 0 }}
                      transition={{ type: 'spring', stiffness: 420, damping: 20, delay: i * 0.06 }}
                    />
                  </>
                ) : (
                  <>
                    <line x1={sx(b.lo)} x2={sx(b.hi)} y1={y} y2={y} stroke="var(--color-series-1)" strokeWidth={2} strokeLinecap="round" />
                    <circle cx={sx(b.share)} cy={y} r={4} fill="var(--color-series-1)" stroke="var(--color-surface)" strokeWidth={2} />
                  </>
                )
              )}
            </g>
          )
        })}
      </svg>
      {active_ && !active_.suppressed && (
        <div
          role="tooltip"
          className="pointer-events-none absolute right-2 top-6 rounded-lg border border-line bg-surface px-2.5 py-1.5 text-xs shadow-sm"
        >
          <div className="font-semibold tabular-nums text-ink">{pct(active_.share)}</div>
          <div className="text-muted">
            {a.bandTooltip(active_.band, pct(active_.lo), pct(active_.hi), fmt.int(active_.n))}
          </div>
        </div>
      )}
      <p className="mt-1 text-xs text-muted">{note}</p>
    </figure>
  )
}
