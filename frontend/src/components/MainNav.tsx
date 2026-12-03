import { m } from 'motion/react'
import { useI18n } from '../i18n/core'
import { href, type Route } from '../lib/router'

type Key = 'home' | 'diabetes' | 'dermatology' | 'analytics' | 'about'
/** Each topic keeps its colour across the site; home uses the ink colour. */
const ITEMS: { route: Route; key: Key; square: string }[] = [
  { route: '/', key: 'home', square: 'bg-ink' },
  { route: '/diabetes', key: 'diabetes', square: 'bg-topic-green' },
  { route: '/dermatology', key: 'dermatology', square: 'bg-topic-salmon' },
  { route: '/analytics', key: 'analytics', square: 'bg-topic-blue' },
  { route: '/about', key: 'about', square: 'bg-topic-yellow' },
]

/** Main menu. The current-page marker slides between items; on phones the items wrap. */
export function MainNav({ current }: { current: Route | null }) {
  const { t } = useI18n()
  return (
    <nav aria-label={t.nav.label}>
      <ul className="flex flex-wrap gap-0.5 border border-line bg-surface p-1 font-mono text-[0.8rem] whitespace-nowrap">
        {ITEMS.map(({ route, key, square }) => {
          const active = route === current
          return (
            <li key={key}>
              <a
                href={href(route)}
                aria-current={active ? 'page' : undefined}
                className={`group relative isolate flex items-center gap-1.5 px-2 py-1.5 transition-colors sm:px-2.5 ${
                  active ? 'text-ink' : 'text-muted hover:text-ink'
                }`}
              >
                {active && (
                  <m.span
                    layoutId="nav-active"
                    data-nav-indicator
                    aria-hidden="true"
                    className="absolute inset-0 -z-10 bg-sunken shadow-[inset_0_-2px_0_var(--color-ink)]"
                    transition={{ type: 'spring', stiffness: 500, damping: 40 }}
                  />
                )}
                <span aria-hidden="true" className={`size-2 transition-transform duration-200 group-hover:rotate-45 ${square}`} />
                {t.nav[key]}
              </a>
            </li>
          )
        })}
      </ul>
    </nav>
  )
}
