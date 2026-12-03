import { useI18n } from '../../i18n/core'
import { href } from '../../lib/router'
import { Highlight } from '../../motion/Highlight'
import { usePrefersReducedMotion } from '../../motion/reducedMotion'
import { ProductCard } from './ProductCard'

export const STEPS_HEADING_ID = 'how-it-works-title'

const pill =
  'group inline-flex items-center gap-2 rounded-full border-2 px-5 py-2.5 font-medium transition-[transform,box-shadow] duration-150 ease-out motion-safe:hover:-translate-y-0.5 motion-safe:active:translate-y-0.5'

export function Hero() {
  const { t } = useI18n()
  const h = t.home
  const reduced = usePrefersReducedMotion()

  function showSteps() {
    const heading = document.getElementById(STEPS_HEADING_ID)
    if (!heading) return
    heading.scrollIntoView({ behavior: reduced ? 'auto' : 'smooth', block: 'start' })
    heading.focus({ preventScroll: true })
  }

  return (
    <div className="grid items-center gap-10 md:grid-cols-[1.15fr_1fr]">
      <div>
        <h1 id="page-title" tabIndex={-1} className="font-display text-4xl leading-[1.1] font-semibold tracking-tight text-balance focus:outline-none sm:text-6xl">
          {h.headlineBefore} <Highlight color="yellow">{h.headlineWord}</Highlight> {h.headlineAfter}
        </h1>
        <p className="mt-5 max-w-xl text-lg leading-relaxed text-muted text-pretty">{h.lead}</p>
        <div className="mt-8 flex flex-wrap gap-3">
          <a href={href('/diabetes')} className={`${pill} border-on-topic bg-topic-yellow text-on-topic shadow-[3px_3px_0_var(--color-on-topic)] hover:shadow-[4px_5px_0_var(--color-on-topic)]`}>
            {h.tryModel}
            <span aria-hidden className="inline-block transition-transform duration-150 motion-safe:group-hover:translate-x-1">
              →
            </span>
          </a>
          <button type="button" onClick={showSteps} className={`${pill} border-ink bg-surface text-ink`}>
            {h.howItWorks}
            <span aria-hidden className="inline-block transition-transform duration-150 motion-safe:group-hover:translate-y-0.5">
              ↓
            </span>
          </button>
        </div>
      </div>
      <ProductCard />
    </div>
  )
}
