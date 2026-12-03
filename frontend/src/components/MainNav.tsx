import { useI18n } from '../i18n/core'
import { href, type Route } from '../lib/router'

const ITEMS: { route: Route; key: 'home' | 'diabetes' | 'dermatology' | 'analytics' }[] = [
  { route: '/', key: 'home' },
  { route: '/diabetes', key: 'diabetes' },
  { route: '/dermatology', key: 'dermatology' },
  { route: '/analytics', key: 'analytics' },
]

/** Main menu. On narrow screens the list scrolls sideways instead of wrapping. */
export function MainNav({ current }: { current: Route | null }) {
  const { t } = useI18n()
  return (
    <nav aria-label={t.nav.label} className="-mx-4 overflow-x-auto px-4 sm:mx-0 sm:px-0">
      <ul className="flex gap-1 whitespace-nowrap">
        {ITEMS.map(({ route, key }) => {
          const active = route === current
          return (
            <li key={key}>
              <a
                href={href(route)}
                aria-current={active ? 'page' : undefined}
                className={
                  'inline-block rounded-lg px-3 py-2 text-sm font-medium transition-colors ' +
                  (active ? 'bg-sunken text-ink' : 'text-muted hover:bg-sunken hover:text-ink')
                }
              >
                {t.nav[key]}
              </a>
            </li>
          )
        })}
      </ul>
    </nav>
  )
}
