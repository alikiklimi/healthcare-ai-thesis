import { ModuleGrid } from '../components/ModuleGrid'
import type { BackendState } from '../hooks/useBackendInfo'
import { useI18n } from '../i18n/core'
import { translateServer } from '../i18n/server'
import { isStaticDemo } from '../lib/api'
import { href, type Route } from '../lib/router'

const code = 'rounded bg-sunken px-1.5 py-0.5 font-mono text-xs'
const CARDS: { route: Route; key: 'diabetes' | 'dermatology' | 'analytics' }[] = [
  { route: '/diabetes', key: 'diabetes' },
  { route: '/dermatology', key: 'dermatology' },
  { route: '/analytics', key: 'analytics' },
]

export function HomePage({ backend }: { backend: BackendState }) {
  const { t } = useI18n()
  return (
    <>
      <div className="max-w-2xl">
        <p className="text-sm font-medium text-accent">{t.brandTagline}</p>
        <h1 id="page-title" tabIndex={-1} className="mt-3 font-display text-4xl font-semibold tracking-tight text-balance focus:outline-none sm:text-5xl">
          Αλικάντζαρος
        </h1>
        <p className="mt-4 text-lg leading-relaxed text-muted text-pretty">{t.intro}</p>
      </div>

      <section className="mt-12" aria-labelledby="explore-heading">
        <h2 id="explore-heading" className="text-sm font-semibold uppercase tracking-wider text-muted">
          {t.pages.explore}
        </h2>
        <ul className="mt-4 grid gap-4 sm:grid-cols-3">
          {CARDS.map(({ route, key }) => (
            <li key={key} className="relative flex flex-col gap-2 rounded-xl border border-line bg-surface p-5 focus-within:outline-2 focus-within:outline-accent">
              <h3 className="text-base font-semibold text-ink">
                {/* The whole card is clickable; the link text is the page name. */}
                <a href={href(route)} className="after:absolute after:inset-0 focus:outline-none">
                  {t.nav[key]}
                </a>
              </h3>
              <p className="text-sm leading-relaxed text-muted">{t.pages.cards[key]}</p>
              <span aria-hidden className="mt-auto text-sm font-medium text-accent">→</span>
            </li>
          ))}
        </ul>
      </section>

      <section className="mt-14" aria-labelledby="modules-heading">
        <h2 id="modules-heading" className="text-sm font-semibold uppercase tracking-wider text-muted">
          {t.modules.heading}
        </h2>
        <div className="mt-4">
          {backend.status === 'loading' && <p className="text-sm text-muted">{t.modules.loading}</p>}
          {backend.status === 'offline' && isStaticDemo() && (
            <p className="rounded-xl border border-line bg-surface p-5 text-sm text-muted">{t.modules.staticUnavailable}</p>
          )}
          {backend.status === 'offline' && !isStaticDemo() && (
            <p className="rounded-xl border border-line bg-surface p-5 text-sm text-muted">
              {t.modules.offlineBefore(translateServer(backend.error, t))}{' '}
              <code className={code}>uvicorn app.main:app --reload</code> {t.modules.offlineIn}{' '}
              <code className={code}>backend/</code>.
            </p>
          )}
          {backend.status === 'online' && <ModuleGrid modules={backend.info.modules} />}
        </div>
      </section>
    </>
  )
}
