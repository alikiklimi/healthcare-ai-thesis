import { useState } from 'react'
import { TableScroll } from './TableScroll'
import { useI18n } from '../i18n/core'
import { analytics, type AnalyticsData, type Band, verdict } from '../lib/analytics'
import { ShareDotChart } from './charts/ShareDotChart'
import { WeeklyLineChart } from './charts/WeeklyLineChart'
import { Disclosure } from './Disclosure'
import { SlidingIndicator } from './SlidingTabs'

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
          className="relative isolate rounded-full border border-line px-3 py-1.5 text-sm transition-colors duration-150 hover:border-ink aria-pressed:border-ink aria-pressed:font-semibold aria-pressed:text-canvas"
        >
          {it.id === active && <SlidingIndicator id={`choice-${label}`} />}
          {it.label}
        </button>
      ))}
    </div>
  )
}

function BandTable({ caption, bands }: { caption: string; bands: Band[] }) {
  const { t, fmt } = useI18n()
  const a = t.analytics
  return (
    <table className="mt-2 w-full text-left text-sm">
      <caption className="text-left text-xs text-muted">{caption}</caption>
      <thead className="border-b border-line text-xs uppercase tracking-wider text-muted">
        <tr>
          <th scope="col" className="py-1.5 pr-3">{a.colBand}</th>
          <th scope="col" className="py-1.5 pr-3">{a.colRows}</th>
          <th scope="col" className="py-1.5">{a.colShare}</th>
        </tr>
      </thead>
      <tbody>
        {bands.map((b) => (
          <tr key={b.band} className="border-b border-line">
            <th scope="row" className="py-1.5 pr-3 font-normal tabular-nums">{b.band}</th>
            <td className="py-1.5 pr-3 tabular-nums">{b.suppressed ? a.fewerThanMin : fmt.int(b.n)}</td>
            <td className="py-1.5 tabular-nums">
              {b.suppressed ? a.suppressed : `${fmt.pct(b.share)} [${fmt.pct(b.lo)}, ${fmt.pct(b.hi)}]`}
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  )
}

function CovidSection({ covid }: { covid: AnalyticsData['covid'] }) {
  const { t, fmt } = useI18n()
  const a = t.analytics
  const [code, setCode] = useState(covid.countries[0].code)
  const selected = covid.countries.find((c) => c.code === code) ?? covid.countries[0]
  const name = (c: { code: string; country: string }) => a.countries[c.code] ?? c.country
  const models = [...new Set(selected.forecast.map((r) => r.model))]
  const cell = (model: string, h: number) => selected.forecast.find((r) => r.model === model && r.h === h)

  return (
    <div className="mt-6">
      <h3 className="text-lg font-semibold">{a.covidTitle}</h3>
      <p className="mt-1 text-sm text-muted">{a.covidIntro(fmt.int(covid.min_train_weeks))}</p>
      <div className="mt-4 grid gap-6 sm:grid-cols-2">
        {covid.countries.map((c) => (
          <WeeklyLineChart
            key={c.code}
            title={name(c)}
            points={c.weekly_cases_approx}
            summary={a.chartSummary(
              name(c),
              fmt.date(c.weekly_cases_approx[0].week),
              fmt.date(c.end),
              fmt.date(c.peak_week),
              fmt.int(c.peak_cases),
            )}
          />
        ))}
      </div>

      <Disclosure id="covid-details" label={a.covidDetailsLabel}>
        <TableScroll className="mt-2" label={a.totalsCaption(fmt.date(covid.window[0]), fmt.date(covid.window[1]))}>
          <table className="w-full min-w-[36rem] text-left text-sm">
            <caption className="text-left text-xs text-muted">
              {a.totalsCaption(fmt.date(covid.window[0]), fmt.date(covid.window[1]))}
            </caption>
            <thead className="border-b border-line text-xs uppercase tracking-wider text-muted">
              <tr>
                <th scope="col" className="py-2 pr-3">{a.colCountry}</th>
                <th scope="col" className="py-2 pr-3">{a.colCases}</th>
                <th scope="col" className="py-2 pr-3">{a.colDeaths}</th>
                <th scope="col" className="py-2">{a.colPeak}</th>
              </tr>
            </thead>
            <tbody>
              {covid.countries.map((c) => (
                <tr key={c.code} className="border-b border-line">
                  <th scope="row" className="py-2 pr-3 font-normal">{name(c)}</th>
                  <td className="py-2 pr-3 tabular-nums">{fmt.int(c.total_cases)}</td>
                  <td className="py-2 pr-3 tabular-nums">
                    {fmt.int(c.total_deaths_reported)}
                    {c.deaths_missing_weeks > 0 && (
                      <span className="text-muted"> {a.weeksMissing(fmt.int(c.deaths_missing_weeks))}</span>
                    )}
                  </td>
                  <td className="py-2 tabular-nums">
                    {fmt.date(c.peak_week)} ({fmt.compact(c.peak_cases)})
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </TableScroll>

        <h4 className="mt-8 text-sm font-semibold">{a.forecastTitle}</h4>
        <p className="mt-1 text-xs text-muted">{a.forecastIntro}</p>
        <Choice
          label={a.countryGroup}
          items={covid.countries.map((c) => ({ id: c.code, label: name(c) }))}
          active={selected.code}
          onSelect={setCode}
        />
        <TableScroll className="mt-3" label={a.forecastCaption(name(selected))}>
          <table className="w-full min-w-[36rem] text-left text-sm">
            <caption className="sr-only">{a.forecastCaption(name(selected))}</caption>
            <thead className="border-b border-line text-xs uppercase tracking-wider text-muted">
              <tr>
                <th scope="col" className="py-2 pr-3">{a.colForecastModel}</th>
                <th scope="col" className="py-2 pr-3">{a.colH1}</th>
                <th scope="col" className="py-2">{a.colH4}</th>
              </tr>
            </thead>
            <tbody>
              {models.map((m) => (
                <tr key={m} className="border-b border-line">
                  <th scope="row" className="py-2 pr-3 font-normal">{a.forecastModels[m] ?? m}</th>
                  {[1, 4].map((h) => {
                    const r = cell(m, h)
                    if (!r) return <td key={h}>—</td>
                    const v = verdict(r)
                    return (
                      <td key={h} className="py-2 pr-3 tabular-nums">
                        {v === 'baseline' || v === 'identical' ? (
                          a.verdicts[v]
                        ) : (
                          <>
                            {fmt.interval({ point: r.diff_vs_naive!, lo: r.lo, hi: r.hi }, true)}{' '}
                            <span className={v === 'better' ? 'font-semibold' : 'text-muted'}>· {a.verdicts[v]}</span>
                          </>
                        )}
                      </td>
                    )
                  })}
                </tr>
              ))}
            </tbody>
          </table>
        </TableScroll>
      </Disclosure>
      <p className="mt-4 text-xs text-muted">{a.dataSource(covid.citation, covid.data_sha256, covid.code)}</p>
    </div>
  )
}

function AgeBmiSection({ datasets }: { datasets: AnalyticsData['age_bmi'] }) {
  const { t, fmt, tx } = useI18n()
  const a = t.analytics
  const [id, setId] = useState(datasets[0].id)
  const d = datasets.find((x) => x.id === id) ?? datasets[0]
  const note = a.ageBmiNote(fmt.int(d.min_cell))
  return (
    <div className="mt-12">
      <h3 className="text-lg font-semibold">{a.ageBmiTitle}</h3>
      <p className="mt-1 text-sm text-muted">{a.ageBmiIntro}</p>
      <Choice
        label={a.datasetGroup}
        items={datasets.map((x) => ({ id: x.id, label: tx(x.title) }))}
        active={d.id}
        onSelect={setId}
      />
      <p className="mt-3 text-sm">{a.ageBmiRows(fmt.int(d.rows), fmt.pct(d.overall_share))}</p>
      <div className="mt-4 grid gap-6 sm:grid-cols-2">
        <ShareDotChart title={a.byAge} bands={d.by_age} overall={d.overall_share} note={note} />
        {d.by_bmi ? (
          <ShareDotChart title={a.byBmi} bands={d.by_bmi} overall={d.overall_share} note={note} />
        ) : (
          <p className="text-sm text-muted">{a.noBmi}</p>
        )}
      </div>
      <Disclosure id="age-bmi-table" label={a.showTable}>
        <div className="text-sm">
          <BandTable caption={a.byAge} bands={d.by_age} />
          {d.by_bmi && <BandTable caption={a.byBmi} bands={d.by_bmi} />}
        </div>
      </Disclosure>
    </div>
  )
}

export function AnalyticsPage({ data = analytics }: { data?: AnalyticsData }) {
  const { t, tx } = useI18n()
  return (
    <section className="mt-10 rounded-[18px] border border-line bg-surface p-5 sm:p-8" aria-labelledby="analytics-title">
      <h2 id="analytics-title" className="font-display text-2xl font-semibold tracking-tight">
        {t.analytics.title}
      </h2>
      <p className="mt-2 text-sm text-muted">{tx(data.status)}</p>
      <CovidSection covid={data.covid} />
      <AgeBmiSection datasets={data.age_bmi} />
    </section>
  )
}
