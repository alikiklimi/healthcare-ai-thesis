import { m } from 'motion/react'
import { useState } from 'react'
import { Disclosure } from './Disclosure'
import { SlidingIndicator } from './SlidingTabs'
import { TableScroll } from './TableScroll'
import { useI18n } from '../i18n/core'
import { type DatasetResults, diabetesResults, direction } from '../lib/diabetesResults'

/** Always visible: what the dataset is, its caveat, and the selected model's headline result. */
function DatasetSummary({ d }: { d: DatasetResults }) {
  const { t, fmt, tx } = useI18n()
  const r = t.results
  const selected = d.models.find((m) => m.selected)
  return (
    <>
      <p className="text-sm text-muted">{tx(d.role)}</p>
      {d.caveat && (
        <p className="mt-2 rounded-lg border border-warn-line bg-warn-bg px-3 py-2 text-sm text-warn-ink">
          <strong className="font-semibold">{r.caveat}</strong> {tx(d.caveat)}
        </p>
      )}
      {selected && (
        <p className="mt-4 font-mono text-sm">
          {r.summary(r.models[selected.model] ?? selected.model, fmt.interval(selected.pr_auc), fmt.num(d.dummy_pr_auc))}
        </p>
      )}
    </>
  )
}

/** One click deeper: the full tables, decision rules and explanations. */
function DatasetDetails({ d }: { d: DatasetResults }) {
  const { t, fmt, tx } = useI18n()
  const r = t.results
  const model = (id: string) => r.models[id] ?? id
  return (
    <div>
      <p className="text-sm">
        {r.heldOut(fmt.int(d.test_rows), fmt.num(d.test_prevalence), fmt.num(d.dummy_pr_auc))}
      </p>

      <TableScroll className="mt-4" label={r.tableCaption(tx(d.title))}>
        <table className="w-full min-w-[36rem] text-left text-sm">
          <caption className="sr-only">{r.tableCaption(tx(d.title))}</caption>
          <thead className="border-b border-line text-xs uppercase tracking-wider text-muted">
            <tr>
              <th scope="col" className="py-2 pr-3">{r.colModel}</th>
              <th scope="col" className="py-2 pr-3">{r.colPrAuc}</th>
              <th scope="col" className="py-2 pr-3">{r.colRocAuc}</th>
              <th scope="col" className="py-2">{r.colDiff}</th>
            </tr>
          </thead>
          <tbody>
            {d.models.map((m) => (
              <tr key={m.model} className={`border-b border-line ${m.selected ? 'font-semibold' : ''}`}>
                <th scope="row" className="py-2 pr-3 font-normal">
                  <span className={m.selected ? 'font-semibold' : ''}>{model(m.model)}</span>
                  {m.selected && (
                    <span className="ml-2 rounded-full bg-sunken px-2 py-0.5 text-[11px] font-medium text-accent">
                      {r.selected}
                    </span>
                  )}
                </th>
                <td className="py-2 pr-3 whitespace-nowrap tabular-nums">{fmt.interval(m.pr_auc)}</td>
                <td className="py-2 pr-3 whitespace-nowrap tabular-nums">{fmt.interval(m.roc_auc)}</td>
                <td className="py-2 whitespace-nowrap tabular-nums">{m.model === 'logreg' ? r.baseline : fmt.interval(m.pr_auc_vs_logreg, true)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </TableScroll>
      <p className="mt-2 text-xs text-muted">
        {r.diffNote}
      </p>

      <h3 className="mt-6 text-sm font-semibold">
        {r.rulesTitle(model(d.selected))}
      </h3>
      <TableScroll className="mt-2" label={r.rulesCaption}>
        <table className="w-full min-w-[36rem] text-left text-sm">
          <caption className="sr-only">{r.rulesCaption}</caption>
          <thead className="border-b border-line text-xs uppercase tracking-wider text-muted">
            <tr>
              <th scope="col" className="py-2 pr-3">{r.colRule}</th>
              <th scope="col" className="py-2 pr-3">{r.colRecall}</th>
              <th scope="col" className="py-2 pr-3">{r.colSpecificity}</th>
              <th scope="col" className="py-2">{r.colPrecision}</th>
            </tr>
          </thead>
          <tbody>
            {d.thresholds.map((p) => (
              <tr key={p.policy} className="border-b border-line">
                <th scope="row" className="py-2 pr-3 font-normal">{r.policies[p.policy] ?? p.policy}</th>
                <td className="py-2 pr-3 whitespace-nowrap tabular-nums">{fmt.interval(p.recall)}</td>
                <td className="py-2 pr-3 whitespace-nowrap tabular-nums">{fmt.interval(p.specificity)}</td>
                <td className="py-2 whitespace-nowrap tabular-nums">{fmt.interval(p.precision)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </TableScroll>

      <h3 className="mt-6 text-sm font-semibold">{r.featuresTitle}</h3>
      <p className="mt-1 text-xs text-muted">
        {r.featuresNote}
      </p>
      <ol className="mt-2 list-decimal space-y-1 pl-5 text-sm">
        {d.top_features.map((f) => (
          <li key={f.feature}>
            <span className="font-medium">{f.feature}</span>{' '}
            <span className="text-muted">({r[direction(f.direction)]})</span>
          </li>
        ))}
      </ol>
      {d.coding_note && (
        <p className="mt-2 text-xs text-muted">
          {r.coding} {tx(d.coding_note)}
        </p>
      )}
      <p className="mt-4 text-xs text-muted">
        {r.modelCard} <code className="rounded bg-sunken px-1 py-0.5 font-mono break-all">{d.model_card}</code> · {r.d5Record}{' '}
        <code className="rounded bg-sunken px-1 py-0.5 font-mono break-all">{d.records.d5}</code>
      </p>
    </div>
  )
}

export function DiabetesResults({ data = diabetesResults }: { data?: typeof diabetesResults }) {
  const { t, tx } = useI18n()
  const [active, setActive] = useState(data.datasets[0]?.id)
  const current = data.datasets.find((d) => d.id === active) ?? data.datasets[0]

  // ARIA tabs pattern: one tab stop; arrow keys, Home and End move between tabs and select them.
  function onTabKey(event: React.KeyboardEvent) {
    const ids = data.datasets.map((d) => d.id)
    const i = ids.indexOf(current?.id)
    const next = { ArrowRight: i + 1, ArrowLeft: i - 1, Home: 0, End: ids.length - 1 }[event.key]
    if (next === undefined || ids.length === 0) return
    event.preventDefault()
    const id = ids[(next + ids.length) % ids.length]
    setActive(id)
    document.getElementById(`tab-${id}`)?.focus()
  }

  return (
    <section className="mt-10 rounded-[18px] border border-line bg-surface p-5 sm:p-8" aria-labelledby="diabetes-results-title">
      <h2 id="diabetes-results-title" className="font-display text-2xl font-semibold tracking-tight">
        {t.results.title}
      </h2>
      <p className="mt-2 text-sm text-muted">
        {t.results.intro} {tx(data.status)}
      </p>

      <div role="tablist" aria-label={t.results.datasetTabs} className="mt-5 flex flex-wrap gap-2" onKeyDown={onTabKey}>
        {data.datasets.map((d) => (
          <button
            key={d.id}
            id={`tab-${d.id}`}
            type="button"
            role="tab"
            aria-selected={d.id === current?.id}
            tabIndex={d.id === current?.id ? 0 : -1}
            aria-controls={`results-${d.id}`}
            onClick={() => setActive(d.id)}
            className="relative isolate rounded-full border border-line px-3 py-1.5 text-sm transition-colors duration-150 hover:border-ink aria-selected:border-ink aria-selected:font-semibold aria-selected:text-canvas"
          >
            {d.id === current?.id && <SlidingIndicator id="results-tab" />}
            {tx(d.title)}
          </button>
        ))}
      </div>

      {current && (
        <div role="tabpanel" id={`results-${current.id}`} aria-labelledby={`tab-${current.id}`} className="mt-6">
          <m.div key={current.id} initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ duration: 0.2 }}>
            <DatasetSummary d={current} />
          </m.div>
          {/* Outside the keyed block, so an open "Show details" stays open across dataset tabs. */}
          <Disclosure id="diabetes-results-details" label={t.results.detailsLabel}>
            <DatasetDetails d={current} />
          </Disclosure>
        </div>
      )}
    </section>
  )
}
