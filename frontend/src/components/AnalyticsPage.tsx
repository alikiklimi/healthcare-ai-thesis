import { useState } from 'react'
import {
  analytics,
  type AnalyticsData,
  type Band,
  compact,
  FORECAST_MODEL_LABELS,
  formatDate,
  pct,
  verdict,
} from '../lib/analytics'
import { ShareDotChart } from './charts/ShareDotChart'
import { WeeklyLineChart } from './charts/WeeklyLineChart'

const VERDICT_TEXT = {
  baseline: 'baseline',
  identical: 'identical to naive',
  better: 'better than naive',
  worse: 'worse than naive',
  'not distinguishable': 'not distinguishable',
} as const

function Choice<T extends { id: string; label: string }>({
  items,
  active,
  onSelect,
  label,
}: {
  items: T[]
  active: string
  onSelect: (id: string) => void
  label: string
}) {
  return (
    <div role="group" aria-label={label} className="mt-3 flex flex-wrap gap-2">
      {items.map((it) => (
        <button
          key={it.id}
          type="button"
          aria-pressed={it.id === active}
          onClick={() => onSelect(it.id)}
          className="rounded-full border border-line px-3 py-1.5 text-sm aria-pressed:border-accent aria-pressed:font-semibold aria-pressed:text-accent"
        >
          {it.label}
        </button>
      ))}
    </div>
  )
}

function BandTable({ caption, bands }: { caption: string; bands: Band[] }) {
  return (
    <table className="mt-2 w-full text-left text-sm">
      <caption className="text-left text-xs text-muted">{caption}</caption>
      <thead className="border-b border-line text-xs uppercase tracking-wider text-muted">
        <tr>
          <th scope="col" className="py-1.5 pr-3">Band</th>
          <th scope="col" className="py-1.5 pr-3">Rows</th>
          <th scope="col" className="py-1.5">Share labelled positive [95% CI]</th>
        </tr>
      </thead>
      <tbody>
        {bands.map((b) => (
          <tr key={b.band} className="border-b border-line">
            <th scope="row" className="py-1.5 pr-3 font-normal tabular-nums">{b.band}</th>
            <td className="py-1.5 pr-3 tabular-nums">{b.suppressed ? 'fewer than the minimum' : b.n.toLocaleString('en')}</td>
            <td className="py-1.5 tabular-nums">
              {b.suppressed ? 'suppressed' : `${pct(b.share)} [${pct(b.lo)}, ${pct(b.hi)}]`}
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  )
}

function CovidSection({ covid }: { covid: AnalyticsData['covid'] }) {
  const [country, setCountry] = useState(covid.countries[0].code)
  const selected = covid.countries.find((c) => c.code === country) ?? covid.countries[0]
  const models = [...new Set(selected.forecast.map((r) => r.model))]
  const cell = (model: string, h: number) => selected.forecast.find((r) => r.model === model && r.h === h)

  return (
    <div className="mt-6">
      <h3 className="text-lg font-semibold">COVID-19: weekly reported cases (WHO)</h3>
      <p className="mt-1 text-sm text-muted">
        Cases reported to WHO each week, which depend on testing and reporting policy; they are not infections. Each
        panel has its own scale. Lines start at the first week that was forecast (after {covid.min_train_weeks} weeks of
        history) and show counts rounded to 3 significant figures; totals and peaks below are exact.
      </p>
      <div className="mt-4 grid gap-6 sm:grid-cols-2">
        {covid.countries.map((c) => (
          <WeeklyLineChart
            key={c.code}
            title={c.country}
            points={c.weekly_cases_approx}
            summary={`Weekly reported COVID-19 cases in ${c.country}, ${formatDate(c.weekly_cases_approx[0].week)} to ${formatDate(c.end)}. Highest week: ${formatDate(c.peak_week)}, ${c.peak_cases.toLocaleString('en')} cases.`}
          />
        ))}
      </div>

      <div className="mt-6 overflow-x-auto">
        <table className="w-full min-w-[36rem] text-left text-sm">
          <caption className="text-left text-xs text-muted">
            {formatDate(covid.window[0])} to {formatDate(covid.window[1])} (exact totals from the report)
          </caption>
          <thead className="border-b border-line text-xs uppercase tracking-wider text-muted">
            <tr>
              <th scope="col" className="py-2 pr-3">Country</th>
              <th scope="col" className="py-2 pr-3">Reported cases</th>
              <th scope="col" className="py-2 pr-3">Reported deaths</th>
              <th scope="col" className="py-2">Highest week</th>
            </tr>
          </thead>
          <tbody>
            {covid.countries.map((c) => (
              <tr key={c.code} className="border-b border-line">
                <th scope="row" className="py-2 pr-3 font-normal">{c.country}</th>
                <td className="py-2 pr-3 tabular-nums">{c.total_cases.toLocaleString('en')}</td>
                <td className="py-2 pr-3 tabular-nums">
                  {c.total_deaths_reported.toLocaleString('en')}
                  {c.deaths_missing_weeks > 0 && <span className="text-muted"> ({c.deaths_missing_weeks} weeks missing)</span>}
                </td>
                <td className="py-2 tabular-nums">
                  {formatDate(c.peak_week)} ({compact(c.peak_cases)})
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <h4 className="mt-8 text-sm font-semibold">Can simple models forecast these counts better than “same as last week”?</h4>
      <p className="mt-1 text-xs text-muted">
        Rolling-origin evaluation on log(1 + cases). Δ = mean absolute error minus that of the naive forecast (negative
        is better), with a 95% moving-block bootstrap interval. A model counts as better or worse only when the
        interval excludes 0.
      </p>
      <Choice
        label="Country"
        items={covid.countries.map((c) => ({ id: c.code, label: c.country }))}
        active={selected.code}
        onSelect={setCountry}
      />
      <div className="mt-3 overflow-x-auto">
        <table className="w-full min-w-[36rem] text-left text-sm">
          <caption className="sr-only">Forecast errors relative to naive for {selected.country}</caption>
          <thead className="border-b border-line text-xs uppercase tracking-wider text-muted">
            <tr>
              <th scope="col" className="py-2 pr-3">Model</th>
              <th scope="col" className="py-2 pr-3">1 week ahead: Δ [95% CI]</th>
              <th scope="col" className="py-2">4 weeks ahead: Δ [95% CI]</th>
            </tr>
          </thead>
          <tbody>
            {models.map((m) => (
              <tr key={m} className="border-b border-line">
                <th scope="row" className="py-2 pr-3 font-normal">{FORECAST_MODEL_LABELS[m] ?? m}</th>
                {[1, 4].map((h) => {
                  const r = cell(m, h)
                  if (!r) return <td key={h}>—</td>
                  const v = verdict(r)
                  return (
                    <td key={h} className="py-2 pr-3 tabular-nums">
                      {v === 'baseline' || v === 'identical' ? (
                        VERDICT_TEXT[v]
                      ) : (
                        <>
                          {r.diff_vs_naive! > 0 ? '+' : ''}
                          {r.diff_vs_naive!.toFixed(3)} [{r.lo!.toFixed(3)}, {r.hi!.toFixed(3)}]{' '}
                          <span className={v === 'better' ? 'font-semibold' : 'text-muted'}>· {VERDICT_TEXT[v]}</span>
                        </>
                      )}
                    </td>
                  )
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="mt-3 text-xs text-muted">
        Data: {covid.citation} (file sha256 {covid.data_sha256}…, code {covid.code}).
      </p>
    </div>
  )
}

function AgeBmiSection({ datasets }: { datasets: AnalyticsData['age_bmi'] }) {
  const [id, setId] = useState(datasets[0].id)
  const d = datasets.find((x) => x.id === id) ?? datasets[0]
  const note = `Share of development rows labelled positive in each band; bands with fewer than ${d.min_cell} rows are suppressed. A description of this sample, not prevalence or anyone's risk.`
  return (
    <div className="mt-12">
      <h3 className="text-lg font-semibold">Diabetes datasets: share labelled positive by age and BMI</h3>
      <p className="mt-1 text-sm text-muted">
        Development rows only (the held-out test rows are never described). Datasets have different targets and samples,
        so their shares are not comparable.
      </p>
      <Choice label="Dataset" items={datasets.map((x) => ({ id: x.id, label: x.title }))} active={d.id} onSelect={setId} />
      <p className="mt-3 text-sm">
        {d.rows.toLocaleString('en')} development rows; {pct(d.overall_share)} labelled positive overall.
      </p>
      <div className="mt-4 grid gap-6 sm:grid-cols-2">
        <ShareDotChart title="By age band" bands={d.by_age} overall={d.overall_share} note={note} />
        {d.by_bmi ? (
          <ShareDotChart title="By BMI band (kg/m²)" bands={d.by_bmi} overall={d.overall_share} note={note} />
        ) : (
          <p className="text-sm text-muted">This dataset has no BMI variable.</p>
        )}
      </div>
      <details className="mt-4 text-sm">
        <summary className="cursor-pointer text-accent">Show as table</summary>
        <BandTable caption="By age band" bands={d.by_age} />
        {d.by_bmi && <BandTable caption="By BMI band" bands={d.by_bmi} />}
      </details>
    </div>
  )
}

export function AnalyticsPage({ data = analytics }: { data?: AnalyticsData }) {
  return (
    <section className="mt-12 rounded-2xl border border-line p-6" aria-labelledby="analytics-title">
      <h2 id="analytics-title" className="text-2xl font-bold">
        Analytics (aggregates only)
      </h2>
      <p className="mt-2 text-sm text-muted">{data.status}</p>
      <CovidSection covid={data.covid} />
      <AgeBmiSection datasets={data.age_bmi} />
    </section>
  )
}
