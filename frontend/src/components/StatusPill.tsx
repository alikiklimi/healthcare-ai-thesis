import type { BackendState } from '../hooks/useBackendInfo'
import { useI18n } from '../i18n/core'
import { isStaticDemo } from '../lib/api'

const DOTS = {
  loading: 'bg-stone-400 motion-safe:animate-pulse',
  online: 'bg-emerald-500',
  offline: 'bg-rose-500',
} as const

const pill =
  'inline-flex items-center gap-2 rounded-full border border-line bg-surface px-3 py-1 font-mono text-xs text-muted'

export function StatusPill({ state }: { state: BackendState }) {
  const { t } = useI18n()
  if (isStaticDemo()) {
    return (
      <span role="status" className={pill}>
        <span aria-hidden className="size-2 rounded-full bg-sky-500" />
        {t.status.staticDemo}
      </span>
    )
  }
  const version = state.status === 'online' ? ` · v${state.info.version}` : ''
  return (
    <span role="status" className={pill}>
      <span aria-hidden className={`size-2 rounded-full ${DOTS[state.status]}`} />
      {t.status[state.status]}
      {version}
    </span>
  )
}
