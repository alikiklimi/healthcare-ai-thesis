import { useI18n } from '../i18n/core'
import { href, type Route } from '../lib/router'
import type { ModuleStatus, ResearchModule } from '../lib/types'

type Page = 'diabetes' | 'dermatology' | 'analytics'

// Where each module can be seen in the app. COVID-19 classification is deferred and has no page.
const WHERE: Record<string, { page: Page; details?: true }> = {
  diabetes: { page: 'diabetes' },
  dermatology: { page: 'dermatology' },
  analytics: { page: 'analytics' },
  explainability: { page: 'diabetes', details: true },
  forecasting: { page: 'analytics' },
}

function ModuleCard({ module }: { module: ResearchModule }) {
  const { t } = useI18n()
  const statusLabel: Record<ModuleStatus, string> = {
    planned: t.modules.statusPlanned,
    in_progress: t.modules.statusInProgress,
    available: t.modules.statusAvailable,
    deferred: t.modules.statusDeferred,
  }
  // Known modules are translated; anything new from the server is shown as sent.
  const [title, description] = t.modules.catalogue[module.id] ?? [module.title, module.description]
  const where = WHERE[module.id]
  return (
    <li
      className={`relative flex flex-col gap-3 rounded-xl border border-line bg-surface p-5 ${
        where ? 'focus-within:outline-2 focus-within:outline-offset-2 focus-within:outline-ink hover:border-ink' : ''
      }`}
    >
      <div className="flex flex-wrap items-center justify-between gap-2">
        <span className="text-[11px] font-semibold uppercase tracking-wider text-muted">
          {module.core ? t.modules.core : t.modules.timeBoxed}
        </span>
        <span className="rounded-full bg-sunken px-2 py-0.5 text-[11px] font-medium text-muted">
          {statusLabel[module.status]}
        </span>
      </div>
      <h3 className="text-base font-semibold text-ink">
        {where ? (
          // The whole card is clickable; the link text is the module name.
          <a href={href(`/${where.page}` as Route)} className="after:absolute after:inset-0 focus:outline-none">
            {title}
          </a>
        ) : (
          title
        )}
      </h3>
      <p className="text-sm leading-relaxed text-muted">{description}</p>
      {where && (
        <p className="mt-auto font-mono text-xs text-muted">
          → {t.modules.onPage(t.nav[where.page])}
          {where.details && t.modules.inDetails(t.details.show)}
        </p>
      )}
    </li>
  )
}

export function ModuleGrid({ modules }: { modules: ResearchModule[] }) {
  const { t } = useI18n()
  return (
    <ul className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3" aria-label={t.modules.heading}>
      {modules.map((m) => (
        <ModuleCard key={m.id} module={m} />
      ))}
    </ul>
  )
}
