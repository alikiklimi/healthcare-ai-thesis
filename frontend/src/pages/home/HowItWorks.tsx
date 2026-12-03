import { TabBox } from '../../components/TabBox'
import { useI18n } from '../../i18n/core'
import { STEPS_HEADING_ID } from './Hero'

const WORD_BG = ['bg-topic-salmon', 'bg-topic-pink', 'bg-topic-green'] as const

export function HowItWorks() {
  const { t, fmt } = useI18n()
  const h = t.home
  return (
    <TabBox tab="01 — 03">
      <h2 id={STEPS_HEADING_ID} tabIndex={-1} className="scroll-mt-24 font-display text-2xl font-semibold tracking-tight focus:outline-none sm:text-3xl">
        {h.stepsTitle}
      </h2>
      <ol className="mt-6 grid gap-6 md:grid-cols-3">
        {h.steps.map(([word, text], i) => (
          <li key={word} className="flex flex-col gap-3">
            <div className="flex items-center gap-3">
              <span aria-hidden className="grid size-8 place-items-center bg-ink font-mono text-sm text-canvas">
                {fmt.int(i + 1)}
              </span>
              <span className={`chunky px-1.5 text-2xl text-on-topic ${WORD_BG[i]}`}>{word}</span>
            </div>
            <p className="leading-relaxed text-muted">{text}</p>
          </li>
        ))}
      </ol>
    </TabBox>
  )
}
