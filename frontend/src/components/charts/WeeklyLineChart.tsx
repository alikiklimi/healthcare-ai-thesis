import { m } from 'motion/react'
import { useId, useRef, useState } from 'react'
import { useChartEntrance } from './useChartEntrance'
import { useI18n } from '../../i18n/core'
import { niceMax, type WeeklyPoint } from '../../lib/analytics'

const W = 480
const H = 210
const M = { top: 22, right: 14, bottom: 26, left: 44 }

const t = (iso: string) => Date.parse(`${iso}T00:00:00Z`)

/**
 * One weekly series: 2px line, 10% area wash, peak dot with a surface ring and a direct label,
 * crosshair + tooltip on pointer and keyboard (← →). Single series, so no legend: the title names it.
 */
export function WeeklyLineChart({ title, points, summary }: { title: string; points: WeeklyPoint[]; summary: string }) {
  const [active, setActive] = useState<number | null>(null)
  const { t: msg, fmt } = useI18n()
  const { compact } = fmt
  const titleId = useId()
  const descId = useId()
  const ref = useRef<HTMLElement>(null)
  const entrance = useChartEntrance(ref)
  if (points.length < 2) return null

  const x0 = t(points[0].week)
  const x1 = t(points[points.length - 1].week)
  const yMax = niceMax(Math.max(...points.map((p) => p.cases)))
  const sx = (iso: string) => M.left + ((t(iso) - x0) / (x1 - x0)) * (W - M.left - M.right)
  const sy = (v: number) => H - M.bottom - (v / yMax) * (H - M.top - M.bottom)

  const line = points.map((p, i) => `${i ? 'L' : 'M'}${sx(p.week).toFixed(1)},${sy(p.cases).toFixed(1)}`).join('')
  const area = `${line}L${sx(points[points.length - 1].week).toFixed(1)},${sy(0)}L${sx(points[0].week).toFixed(1)},${sy(0)}Z`
  const yTicks = [0, yMax / 2, yMax]
  const years: number[] = []
  for (let y = new Date(x0).getUTCFullYear() + 1; Date.UTC(y, 0, 1) <= x1; y++) years.push(y)
  const peak = points.reduce((best, p, i) => (p.cases > points[best].cases ? i : best), 0)
  const peakRight = sx(points[peak].week) > W * 0.6

  function nearest(clientX: number, rect: DOMRect) {
    const xv = ((clientX - rect.left) / rect.width) * W
    let best = 0
    points.forEach((p, i) => {
      if (Math.abs(sx(p.week) - xv) < Math.abs(sx(points[best].week) - xv)) best = i
    })
    setActive(best)
  }

  const a = active === null ? null : points[active]
  return (
    <figure ref={ref} data-chart-drawn={entrance.drawn || undefined} className="relative m-0">
      <figcaption id={titleId} className="text-sm font-semibold">
        {title}
      </figcaption>
      <p id={descId} className="sr-only">
        {summary} {msg.analytics.chartKeys}
      </p>
      <svg
        viewBox={`0 0 ${W} ${H}`}
        className="mt-1 w-full touch-none select-none outline-offset-2 focus-visible:outline-2 focus-visible:outline-accent"
        tabIndex={0}
        role="img"
        aria-labelledby={titleId}
        aria-describedby={descId}
        onPointerMove={(e) => nearest(e.clientX, e.currentTarget.getBoundingClientRect())}
        onPointerLeave={() => setActive(null)}
        onFocus={() => setActive((v) => v ?? points.length - 1)}
        onBlur={() => setActive(null)}
        onKeyDown={(e) => {
          if (e.key === 'ArrowLeft' || e.key === 'ArrowRight') {
            e.preventDefault()
            const step = e.key === 'ArrowLeft' ? -1 : 1
            setActive((v) => Math.min(points.length - 1, Math.max(0, (v ?? points.length - 1) + step)))
          }
        }}
      >
        {yTicks.map((v) => (
          <g key={v}>
            <line x1={M.left} x2={W - M.right} y1={sy(v)} y2={sy(v)} className="stroke-line" strokeWidth={1} />
            <text x={M.left - 6} y={sy(v)} dy="0.32em" textAnchor="end" className="fill-muted text-[11px] tabular-nums">
              {compact(v)}
            </text>
          </g>
        ))}
        {years.map((y) => {
          const x = sx(`${y}-01-01`)
          return (
            <g key={y}>
              <line x1={x} x2={x} y1={H - M.bottom} y2={H - M.bottom + 4} className="stroke-line" strokeWidth={1} />
              <text x={x} y={H - 6} textAnchor="middle" className="fill-muted text-[11px] tabular-nums">
                {y}
              </text>
            </g>
          )
        })}
        {entrance.animate ? (
          <>
            {/* Line draws in, then the area wash fades in, then the peak dot pops. */}
            <m.path d={area} fill="var(--color-series-1)" initial={{ fillOpacity: 0 }} animate={{ fillOpacity: entrance.shown ? 0.1 : 0 }} transition={{ duration: 0.4, delay: 0.5 }} />
            <m.path
              d={line}
              fill="none"
              stroke="var(--color-series-1)"
              strokeWidth={2}
              strokeLinejoin="round"
              strokeLinecap="round"
              initial={{ pathLength: 0 }}
              animate={{ pathLength: entrance.shown ? 1 : 0 }}
              transition={{ duration: 0.9, ease: 'easeOut' }}
            />
            <m.circle
              cx={sx(points[peak].week)}
              cy={sy(points[peak].cases)}
              fill="var(--color-series-1)"
              stroke="var(--color-surface)"
              strokeWidth={2}
              initial={{ r: 0 }}
              animate={{ r: entrance.shown ? 4 : 0 }}
              transition={{ type: 'spring', stiffness: 400, damping: 18, delay: 0.9 }}
            />
          </>
        ) : (
          <>
            <path d={area} fill="var(--color-series-1)" fillOpacity={0.1} />
            <path d={line} fill="none" stroke="var(--color-series-1)" strokeWidth={2} strokeLinejoin="round" strokeLinecap="round" />
            <circle cx={sx(points[peak].week)} cy={sy(points[peak].cases)} r={4} fill="var(--color-series-1)" stroke="var(--color-surface)" strokeWidth={2} />
          </>
        )}
        <text
          x={sx(points[peak].week) + (peakRight ? -8 : 8)}
          y={sy(points[peak].cases)}
          dy="0.32em"
          textAnchor={peakRight ? 'end' : 'start'}
          className="fill-ink text-[11px] font-medium"
        >
          {msg.analytics.peak(compact(points[peak].cases))}
        </text>
        {a && (
          <g pointerEvents="none">
            <line x1={sx(a.week)} x2={sx(a.week)} y1={M.top} y2={H - M.bottom} className="stroke-muted" strokeWidth={1} />
            <circle cx={sx(a.week)} cy={sy(a.cases)} r={4} fill="var(--color-series-1)" stroke="var(--color-surface)" strokeWidth={2} />
          </g>
        )}
      </svg>
      <div aria-live="polite" className="sr-only">
        {a ? msg.analytics.weekReadout(fmt.date(a.week), fmt.int(a.cases)) : ''}
      </div>
      {a && (
        <div
          role="tooltip"
          className="pointer-events-none absolute top-6 rounded-lg border border-line bg-surface px-2.5 py-1.5 text-xs shadow-sm"
          style={sx(a.week) > W / 2 ? { right: `${((W - sx(a.week)) / W) * 100 + 2}%` } : { left: `${(sx(a.week) / W) * 100 + 2}%` }}
        >
          <div className="font-semibold tabular-nums text-ink">≈ {fmt.int(a.cases)}</div>
          <div className="text-muted">{msg.analytics.weekEnding(fmt.date(a.week))}</div>
        </div>
      )}
    </figure>
  )
}
