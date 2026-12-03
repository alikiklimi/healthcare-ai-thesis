import type { ReactNode } from 'react'

/** A bordered box with a small monospace tab label sitting on its top edge. */
export function TabBox({ tab, children, className = '' }: { tab: ReactNode; children: ReactNode; className?: string }) {
  return (
    <div className={className}>
      <div className="relative z-10 -mb-px inline-block rounded-t-lg border border-b-0 border-line bg-surface px-3 py-1 font-mono text-xs text-muted">
        {tab}
      </div>
      <div className="rounded-[18px] rounded-tl-none border border-line bg-surface p-5 sm:p-7">{children}</div>
    </div>
  )
}
