import type { ModuleStatus, ResearchModule } from '../lib/types'

const statusLabel: Record<ModuleStatus, string> = {
  planned: 'Planned',
  in_progress: 'In progress',
  available: 'Available',
}

function ModuleCard({ module }: { module: ResearchModule }) {
  return (
    <li className="flex flex-col gap-3 rounded-xl border border-line bg-surface p-5">
      <div className="flex items-center justify-between gap-2">
        <span className="text-[11px] font-semibold uppercase tracking-wider text-muted">
          {module.core ? 'Core' : 'Time-boxed'}
        </span>
        <span className="rounded-full bg-sunken px-2 py-0.5 text-[11px] font-medium text-muted">
          {statusLabel[module.status]}
        </span>
      </div>
      <h3 className="text-base font-semibold text-ink">{module.title}</h3>
      <p className="text-sm leading-relaxed text-muted">{module.description}</p>
    </li>
  )
}

export function ModuleGrid({ modules }: { modules: ResearchModule[] }) {
  return (
    <ul className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3" aria-label="Research modules">
      {modules.map((m) => (
        <ModuleCard key={m.id} module={m} />
      ))}
    </ul>
  )
}
