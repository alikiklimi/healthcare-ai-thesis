import type { ReactNode } from 'react'
import { TableScroll } from '../components/TableScroll'
import { useI18n } from '../i18n/core'
import { analytics } from '../lib/analytics'
import { PageHeading } from './PageHeading'

const REPRODUCE_URL = 'https://github.com/alikiklimi/healthcare-ai-thesis/blob/main/docs/reproducibility/REPRODUCE.md'

// Sizes from docs/claude/DATASET_REGISTRY.md and DERMATOLOGY_DATA_AUDIT.md (whole files, before the split).
const ROWS = { pima: 768, early: 520, cdc: 253_680 } as const
const HAM = { images: 10_015, lesions: 7_470 } as const
const DATASETS = ['pima', 'early', 'cdc', 'who', 'ham'] as const

function Section({ id, title, children }: { id: string; title: string; children: ReactNode }) {
  return (
    <section className="mt-12 max-w-3xl" aria-labelledby={id}>
      <h2 id={id} className="font-display text-2xl font-semibold tracking-tight">
        {title}
      </h2>
      <div className="mt-3 space-y-3 leading-relaxed text-ink">{children}</div>
    </section>
  )
}

export function AboutPage() {
  const { t, fmt } = useI18n()
  const a = t.about
  const d = a.datasets
  const sizes = {
    pima: d.pima.size(fmt.int(ROWS.pima)),
    early: d.early.size(fmt.int(ROWS.early)),
    cdc: d.cdc.size(fmt.int(ROWS.cdc)),
    who: d.who.size(),
    ham: d.ham.size(fmt.int(HAM.images), fmt.int(HAM.lesions)),
  }
  return (
    <>
      <PageHeading title={t.nav.about} lead={a.lead} />

      <Section id="about-what" title={a.whatTitle}>
        {a.what.map((p) => (
          <p key={p}>{p}</p>
        ))}
      </Section>

      <Section id="about-data" title={a.dataTitle}>
        <p>{a.dataIntro}</p>
        <TableScroll label={a.dataCaption} className="mt-4">
          <table className="w-full min-w-[36rem] text-left text-sm">
            <caption className="sr-only">{a.dataCaption}</caption>
            <thead className="border-b border-line text-xs uppercase tracking-wider text-muted">
              <tr>
                <th scope="col" className="py-2 pr-3 font-semibold">{a.dataHead.name}</th>
                <th scope="col" className="py-2 pr-3 font-semibold">{a.dataHead.size}</th>
                <th scope="col" className="py-2 pr-3 font-semibold">{a.dataHead.use}</th>
                <th scope="col" className="py-2 font-semibold">{a.dataHead.source}</th>
              </tr>
            </thead>
            <tbody>
              {DATASETS.map((k) => (
                <tr key={k} className="border-b border-line align-top">
                  <th scope="row" className="py-2 pr-3 font-medium">{d[k].name}</th>
                  <td className="py-2 pr-3 tabular-nums">{sizes[k]}</td>
                  <td className="py-2 pr-3">{d[k].use}</td>
                  <td className="py-2 text-muted">{d[k].source}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </TableScroll>
        <p className="text-sm text-muted">{a.dataNote}</p>
      </Section>

      <Section id="about-method" title={a.methodTitle}>
        <ol className="space-y-4">
          {a.method.map((step, i) => (
            <li key={step.title} className="flex gap-4">
              <span aria-hidden className="flex size-7 shrink-0 items-center justify-center rounded-full bg-sunken text-sm font-semibold text-accent tabular-nums">
                {i + 1}
              </span>
              <div>
                <h3 className="font-semibold">{step.title}</h3>
                <p className="mt-1 text-muted">{step.body}</p>
              </div>
            </li>
          ))}
        </ol>
        <p className="rounded-xl border border-warn-line bg-warn-bg px-4 py-3 text-sm text-warn-ink">{a.pimaNote}</p>
      </Section>

      <Section id="about-other" title={a.otherTitle}>
        {a.other.map((p) => (
          <p key={p}>{p}</p>
        ))}
      </Section>

      <Section id="about-limits" title={a.limitsTitle}>
        <ul className="list-disc space-y-2 pl-5">
          {a.limits.map((p) => (
            <li key={p}>{p}</li>
          ))}
        </ul>
      </Section>

      <Section id="about-repro" title={a.reproTitle}>
        <p>{a.repro}</p>
        <p>
          <a href={REPRODUCE_URL} className="font-medium text-accent underline underline-offset-4" rel="noopener">
            {a.reproLink}
          </a>
        </p>
      </Section>

      <Section id="about-built" title={a.builtTitle}>
        <p>{a.built}</p>
      </Section>

      <Section id="about-credits" title={a.creditsTitle}>
        <p className="text-sm text-muted">
          {a.credits} {analytics.covid.citation}
        </p>
      </Section>
    </>
  )
}
