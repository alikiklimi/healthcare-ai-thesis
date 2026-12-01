import type { BackendState } from '../hooks/useBackendInfo'
import { isStaticDemo } from '../lib/api'

const styles = {
  loading: { dot: 'bg-stone-400 animate-pulse', label: 'Connecting…' },
  online: { dot: 'bg-emerald-500', label: 'API online' },
  offline: { dot: 'bg-rose-500', label: 'API offline' },
} as const

export function StatusPill({ state }: { state: BackendState }) {
  if (isStaticDemo()) {
    return (
      <span
        role="status"
        className="inline-flex items-center gap-2 rounded-full border border-line bg-surface px-3 py-1 text-xs font-medium text-muted"
      >
        <span aria-hidden className="size-2 rounded-full bg-sky-500" />
        Static demo · runs in your browser
      </span>
    )
  }
  const { dot, label } = styles[state.status]
  const version = state.status === 'online' ? ` · v${state.info.version}` : ''
  return (
    <span
      role="status"
      className="inline-flex items-center gap-2 rounded-full border border-line bg-surface px-3 py-1 text-xs font-medium text-muted"
    >
      <span aria-hidden className={`size-2 rounded-full ${dot}`} />
      {label}
      {version}
    </span>
  )
}
