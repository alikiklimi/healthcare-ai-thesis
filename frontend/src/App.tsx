import { ModuleGrid } from './components/ModuleGrid'
import { StatusPill } from './components/StatusPill'
import { useBackendInfo } from './hooks/useBackendInfo'
import { DiabetesDemo } from './components/DiabetesDemo'
import { DiabetesResults } from './components/DiabetesResults'
import { AnalyticsPage } from './components/AnalyticsPage'
import { DermatologyDemo } from './components/DermatologyDemo'
import { isStaticDemo } from './lib/api'

const FALLBACK_DISCLAIMER =
  'Research prototype for a BSc dissertation. Not a medical device. Not for diagnosis, treatment or any medical decision.'

export default function App() {
  const backend = useBackendInfo()
  const disclaimer = backend.status === 'online' ? backend.info.disclaimer : FALLBACK_DISCLAIMER

  return (
    <div className="min-h-dvh bg-canvas text-ink">
      <a
        href="#main"
        className="sr-only rounded-lg bg-surface px-4 py-2 text-sm font-medium text-ink shadow focus:not-sr-only focus:fixed focus:top-3 focus:left-3 focus:z-50 focus:outline-2 focus:outline-accent"
      >
        Skip to main content
      </a>
      <header className="border-b border-line">
        <div className="mx-auto flex max-w-5xl items-center justify-between gap-4 px-4 py-4 sm:px-6">
          <span className="font-display text-lg font-semibold tracking-tight">Αλικάντζαρος</span>
          <StatusPill state={backend} />
        </div>
      </header>

      <main id="main" tabIndex={-1} className="focus:outline-none mx-auto max-w-5xl px-4 py-12 sm:px-6 sm:py-16">
        <section className="max-w-2xl">
          <p className="text-sm font-medium text-accent">Healthcare AI · research prototype</p>
          <h1 className="mt-3 font-display text-4xl font-semibold tracking-tight text-balance sm:text-5xl">
            Αλικάντζαρος
          </h1>
          <p className="mt-4 text-lg leading-relaxed text-muted text-pretty">
            A research environment for evaluating machine-learning models on public medical datasets
            — tabular classification, dermoscopic imaging and descriptive analytics — with
            explanations clearly labelled as model-based.
          </p>
        </section>

        <aside
          aria-label="Disclaimer"
          className="mt-8 max-w-2xl rounded-xl border border-warn-line bg-warn-bg px-4 py-3 text-sm text-warn-ink"
        >
          <strong className="font-semibold">Not for medical use.</strong> {disclaimer}
        </aside>

        <section className="mt-14" aria-labelledby="modules-heading">
          <h2 id="modules-heading" className="text-sm font-semibold uppercase tracking-wider text-muted">
            Research modules
          </h2>
          <div className="mt-4">
            {backend.status === 'loading' && <p className="text-sm text-muted">Loading modules…</p>}
            {backend.status === 'offline' && isStaticDemo() && (
              <p className="rounded-xl border border-line bg-surface p-5 text-sm text-muted">
                The module overview is not available in this static demo.
              </p>
            )}
            {backend.status === 'offline' && !isStaticDemo() && (
              <p className="rounded-xl border border-line bg-surface p-5 text-sm text-muted">
                Can’t reach the API ({backend.error}). Start the backend with{' '}
                <code className="rounded bg-sunken px-1.5 py-0.5 font-mono text-xs">uvicorn app.main:app --reload</code>{' '}
                in <code className="rounded bg-sunken px-1.5 py-0.5 font-mono text-xs">backend/</code>.
              </p>
            )}
            {backend.status === 'online' && <ModuleGrid modules={backend.info.modules} />}
          </div>
        </section>

        {/* Diabetes: formal D5 model demo and the committed final-test results */}
        <DiabetesDemo />
        <DiabetesResults />

        {/* WP9 W7: aggregate COVID and age/BMI analytics (decision #38) */}
        <AnalyticsPage />

        {/* Dermatology upload pipeline: validation only, placeholder model */}
        <DermatologyDemo />

      </main>

      <footer className="border-t border-line">
        <div className="mx-auto max-w-5xl px-4 py-6 text-xs text-muted sm:px-6">
          BSc dissertation research prototype. No patient data is stored.
        </div>
      </footer>
    </div>
  )
}
