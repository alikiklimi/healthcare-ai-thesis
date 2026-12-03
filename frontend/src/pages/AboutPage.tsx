import type { ReactNode } from 'react'
import { TabBox } from '../components/TabBox'
import { TableScroll } from '../components/TableScroll'
import { useI18n } from '../i18n/core'
import { analytics } from '../lib/analytics'
import { Reveal } from '../motion/Reveal'
import { PageHeading } from './PageHeading'

const REPRODUCE_URL = 'https://github.com/alikiklimi/healthcare-ai-thesis/blob/main/docs/reproducibility/REPRODUCE.md'

// Sizes from docs/claude/DATASET_REGISTRY.md and DERMATOLOGY_DATA_AUDIT.md (whole files, before the split).
const ROWS = { pima: 768, early: 520, cdc: 253_680 } as const
const HAM = { images: 10_015, lesions: 7_470 } as const
const DATASETS = ['pima', 'early', 'cdc', 'who', 'ham'] as const

/** The method's six steps under the home page's three words: split (1), compare (2–4), check (5–6). */
const GROUPS = [[0], [1, 2, 3], [4, 5]] as const
const WORD_BG = ['bg-topic-salmon', 'bg-topic-pink', 'bg-topic-green'] as const
const card = 'rounded-[18px] border border-line bg-surface p-5 sm:p-7'

function Section({ id, title, children, wide = false, boxed = false }: { id: string; title: string; children: ReactNode; wide?: boolean; boxed?: boolean }) {
  return (
    <Reveal as="section" className={`mt-12 ${wide ? '' : 'max-w-3xl'} ${boxed ? card : ''}`} aria-labelledby={id}>
      <h2 id={id} className="font-display text-2xl font-semibold tracking-tight">
        {title}
      </h2>
      <div className="mt-3 space-y-3 leading-relaxed text-ink">{children}</div>
    </Reveal>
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
      <PageHeading title={t.nav.about} lead={a.lead} color="yellow" />

      <Section id="about-what" title={a.whatTitle} boxed>
        {a.what.map((p) => (
          <p key={p}>{p}</p>
        ))}
      </Section>

      <Section id="about-data" title={a.dataTitle} wide>
        <p>{a.dataIntro}</p>
        {/* Cards on phones, the table on wider screens; the hidden one is display:none for everyone. */}
        <ul aria-label={a.dataCaption} className="mt-4 grid gap-3 sm:hidden">
          {DATASETS.map((k) => (
            <li key={k} className={card}>
              <h3 className="font-semibold">{d[k].name}</h3>
              <dl className="mt-2 grid grid-cols-[auto_1fr] gap-x-3 gap-y-1 text-sm">
                <dt className="font-mono text-xs leading-5 text-muted">{a.dataHead.size}</dt>
                <dd className="tabular-nums">{sizes[k]}</dd>
                <dt className="font-mono text-xs leading-5 text-muted">{a.dataHead.use}</dt>
                <dd>{d[k].use}</dd>
                <dt className="font-mono text-xs leading-5 text-muted">{a.dataHead.source}</dt>
                <dd className="text-muted">{d[k].source}</dd>
              </dl>
            </li>
          ))}
        </ul>
        <TableScroll label={a.dataCaption} className="mt-4 hidden sm:block">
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

      <Section id="about-method" title={a.methodTitle} wide>
        <TabBox tab="01 — 06">
          <div className="grid gap-8 md:grid-cols-3">
            {GROUPS.map((group, g) => (
              <div key={g}>
                <span className={`chunky inline-block px-1.5 text-2xl text-on-topic ${WORD_BG[g]}`}>{t.home.steps[g][0]}</span>
                <ol start={group[0] + 1} className="mt-4 space-y-5">
                  {group.map((i) => (
                    <li key={i} className="flex gap-3">
                      <span className="grid size-7 shrink-0 place-items-center bg-ink font-mono text-sm text-canvas">{fmt.int(i + 1)}</span>
                      <div>
                        <h3 className="font-semibold">{a.method[i].title}</h3>
                        <p className="mt-1 text-sm leading-relaxed text-muted">{a.method[i].body}</p>
                      </div>
                    </li>
                  ))}
                </ol>
              </div>
            ))}
          </div>
        </TabBox>
        <p className="rounded-xl border border-warn-line bg-warn-bg px-4 py-3 text-sm text-warn-ink">{a.pimaNote}</p>
      </Section>

      <Section id="about-other" title={a.otherTitle}>
        {a.other.map((p) => (
          <p key={p}>{p}</p>
        ))}
      </Section>

      <Section id="about-limits" title={a.limitsTitle} boxed>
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

      <Section id="about-credits" title={a.creditsTitle}>
        <p className="text-sm text-muted">
          {a.credits} {analytics.covid.citation}
        </p>
      </Section>
    </>
  )
}
