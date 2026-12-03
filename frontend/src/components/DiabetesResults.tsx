import { useState } from 'react'
import {
  type DatasetResults,
  diabetesResults,
  directionLabel,
  formatInterval,
  MODEL_LABELS,
  POLICY_LABELS,
} from '../lib/diabetesResults'

function DatasetPanel({ d }: { d: DatasetResults }) {
  return (
    <div role="tabpanel" id={`results-${d.id}`} aria-labelledby={`tab-${d.id}`} className="mt-6">
      <p className="text-sm text-muted">{d.role}</p>
      {d.caveat && (
        <p className="mt-2 rounded-lg border border-warn-line bg-warn-bg px-3 py-2 text-sm text-warn-ink">
          <strong className="font-semibold">Caveat:</strong> {d.caveat}
        </p>
      )}
      <p className="mt-3 text-sm">
        Held-out test set: {d.test_rows.toLocaleString('en')} rows, evaluated once; positive share{' '}
        {d.test_prevalence.toFixed(3)} (a model with no skill has PR-AUC ≈ {d.dummy_pr_auc.toFixed(3)}).
      </p>

      <div className="mt-4 overflow-x-auto">
        <table className="w-full min-w-[36rem] text-left text-sm">
          <caption className="sr-only">{d.title}: test performance by model, with 95% intervals</caption>
          <thead className="border-b border-line text-xs uppercase tracking-wider text-muted">
            <tr>
              <th scope="col" className="py-2 pr-3">Model</th>
              <th scope="col" className="py-2 pr-3">PR-AUC [95% CI]</th>
              <th scope="col" className="py-2 pr-3">ROC-AUC [95% CI]</th>
              <th scope="col" className="py-2">PR-AUC minus logistic regression</th>
            </tr>
          </thead>
          <tbody>
            {d.models.map((m) => (
              <tr key={m.model} className={`border-b border-line ${m.selected ? 'font-semibold' : ''}`}>
                <th scope="row" className="py-2 pr-3 font-normal">
                  <span className={m.selected ? 'font-semibold' : ''}>{MODEL_LABELS[m.model] ?? m.model}</span>
                  {m.selected && (
                    <span className="ml-2 rounded-full bg-sunken px-2 py-0.5 text-[11px] font-medium text-accent">
                      selected by CV
                    </span>
                  )}
                </th>
                <td className="py-2 pr-3 tabular-nums">{formatInterval(m.pr_auc)}</td>
                <td className="py-2 pr-3 tabular-nums">{formatInterval(m.roc_auc)}</td>
                <td className="py-2 tabular-nums">{m.model === 'logreg' ? 'baseline' : formatInterval(m.pr_auc_vs_logreg, true)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="mt-2 text-xs text-muted">
        An interval for the difference that contains 0 means this test set does not distinguish the two models.
      </p>

      <h3 className="mt-6 text-sm font-semibold">
        Decision rules for the selected model ({MODEL_LABELS[d.selected] ?? d.selected})
      </h3>
      <div className="mt-2 overflow-x-auto">
        <table className="w-full min-w-[36rem] text-left text-sm">
          <caption className="sr-only">Recall, specificity and precision of each decision rule on the test set</caption>
          <thead className="border-b border-line text-xs uppercase tracking-wider text-muted">
            <tr>
              <th scope="col" className="py-2 pr-3">Rule (threshold fixed before testing)</th>
              <th scope="col" className="py-2 pr-3">Recall</th>
              <th scope="col" className="py-2 pr-3">Specificity</th>
              <th scope="col" className="py-2">Precision</th>
            </tr>
          </thead>
          <tbody>
            {d.thresholds.map((t) => (
              <tr key={t.policy} className="border-b border-line">
                <th scope="row" className="py-2 pr-3 font-normal">{POLICY_LABELS[t.policy] ?? t.policy}</th>
                <td className="py-2 pr-3 tabular-nums">{formatInterval(t.recall)}</td>
                <td className="py-2 pr-3 tabular-nums">{formatInterval(t.specificity)}</td>
                <td className="py-2 tabular-nums">{formatInterval(t.precision)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <h3 className="mt-6 text-sm font-semibold">What the selected model relies on most</h3>
      <p className="mt-1 text-xs text-muted">
        SHAP-style explanations on development rows. They describe the model, not causes of diabetes.
      </p>
      <ol className="mt-2 list-decimal space-y-1 pl-5 text-sm">
        {d.top_features.map((f) => (
          <li key={f.feature}>
            <span className="font-medium">{f.feature}</span>{' '}
            <span className="text-muted">({directionLabel(f.direction)})</span>
          </li>
        ))}
      </ol>
      {d.coding_note && <p className="mt-2 text-xs text-muted">Coding: {d.coding_note}</p>}
      <p className="mt-4 text-xs text-muted">
        Model card: <code className="rounded bg-sunken px-1 py-0.5 font-mono">{d.model_card}</code> · D5 record{' '}
        <code className="rounded bg-sunken px-1 py-0.5 font-mono">{d.records.d5}</code>
      </p>
    </div>
  )
}

export function DiabetesResults({ data = diabetesResults }: { data?: typeof diabetesResults }) {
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
    <section className="mt-12 rounded-2xl border border-line p-6" aria-labelledby="diabetes-results-title">
      <h2 id="diabetes-results-title" className="text-2xl font-bold">
        Diabetes results: final test (D5)
      </h2>
      <p className="mt-2 text-sm text-muted">
        Each dataset is a different task with its own target and population, so scores must not be compared across
        datasets. {data.status}
      </p>

      <div role="tablist" aria-label="Dataset" className="mt-5 flex flex-wrap gap-2" onKeyDown={onTabKey}>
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
            className="rounded-full border border-line px-3 py-1.5 text-sm aria-selected:border-accent aria-selected:font-semibold aria-selected:text-accent"
          >
            {d.title}
          </button>
        ))}
      </div>

      {current && <DatasetPanel d={current} />}
    </section>
  )
}
