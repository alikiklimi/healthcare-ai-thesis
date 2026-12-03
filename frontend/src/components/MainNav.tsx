import { useI18n } from '../i18n/core'
import { href, type Route } from '../lib/router'

const ITEMS: { route: Route; key: 'home' | 'diabetes' | 'dermatology' | 'analytics' | 'about' }[] = [
  { route: '/', key: 'home' },
  { route: '/diabetes', key: 'diabetes' },
  { route: '/dermatology', key: 'dermatology' },
  { route: '/analytics', key: 'analytics' },
  { route: '/about', key: 'about' },
]

/** Main menu. On narrow screens the items wrap onto a second line, so all stay visible. */
export function MainNav({ current }: { current: Route | null }) {
  const { t } = useI18n()
  return (
    <nav aria-label={t.nav.label} className="-mx-2 sm:mx-0">
      <ul className="flex flex-wrap gap-0.5 whitespace-nowrap sm:gap-1">
        {ITEMS.map(({ route, key }) => {
          const active = route === current
          return (
            <li key={key}>
              <a
                href={href(route)}
                aria-current={active ? 'page' : undefined}
                className={
                  'inline-block rounded-lg px-2 py-2 text-sm font-medium transition-colors sm:px-3 ' +
                  (active
                    ? 'bg-sunken text-ink shadow-[inset_0_-2px_0_var(--color-accent)]'
                    : 'text-muted hover:bg-sunken hover:text-ink')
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
