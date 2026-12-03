import { useI18n } from '../../i18n/core'
import { href, type Route } from '../../lib/router'

type Key = 'diabetes' | 'dermatology' | 'analytics'

const stroke = { fill: 'none', stroke: 'currentColor', strokeWidth: 2, strokeLinecap: 'round', strokeLinejoin: 'round' } as const

/** Simple line icons drawn for this site: a drop, a lesion, a chart line. */
const ICONS: Record<Key, React.ReactNode> = {
  diabetes: <path {...stroke} d="M16 4c5 7 8 11.5 8 15a8 8 0 0 1-16 0c0-3.5 3-8 8-15Z M12.5 20.5a3.5 3.5 0 0 0 3.5 3.5" />,
  dermatology: (
    <g {...stroke}>
      <path d="M9 15c0-5 4-8 8-7.5s7 3.5 6.5 8-3.5 8.5-8.5 8.5S9 20 9 15Z" />
      <circle cx="14" cy="14" r="1" />
      <circle cx="18.5" cy="18" r="1.3" />
    </g>
  ),
  analytics: <path {...stroke} d="M5 26h22 M6 21l6-6 5 4 9-10" />,
}

const CARDS: { route: Route; key: Key; bg: string }[] = [
  { route: '/diabetes', key: 'diabetes', bg: 'bg-topic-green' },
  { route: '/dermatology', key: 'dermatology', bg: 'bg-topic-salmon' },
  { route: '/analytics', key: 'analytics', bg: 'bg-topic-blue' },
]

export function TopicCards() {
  const { t } = useI18n()
  return (
    <>
      <h2 id="topics-heading" className="font-mono text-xs text-muted">
        {t.home.topicsTitle}
      </h2>
      <ul className="mt-4 grid gap-5 sm:grid-cols-3">
        {CARDS.map(({ route, key, bg }) => (
          <li
            key={key}
            className="group relative flex flex-col overflow-hidden rounded-[18px] border border-line bg-surface transition-[transform,box-shadow] duration-200 ease-out focus-within:outline-2 focus-within:outline-offset-2 focus-within:outline-ink hover:shadow-[0_14px_30px_-18px_rgba(43,20,26,0.45)] motion-safe:hover:-translate-y-1 motion-safe:hover:-rotate-[0.6deg]"
          >
            <div className={`flex items-center justify-between px-5 py-4 text-on-topic ${bg}`}>
              <svg aria-hidden viewBox="0 0 32 32" className="size-9 transition-transform duration-300 motion-safe:group-hover:rotate-12">
                {ICONS[key]}
              </svg>
              <span aria-hidden className="font-mono text-xs">{t.home.topicGo[key]} →</span>
            </div>
            <div className="flex flex-1 flex-col gap-2 p-5">
              <h3 className="font-display text-lg font-semibold text-ink">
                {/* The whole card is clickable; the link text is the page name. */}
                <a href={href(route)} className="after:absolute after:inset-0 focus:outline-none">
                  {t.nav[key]}
                </a>
              </h3>
              <p className="text-sm leading-relaxed text-muted">{t.pages.cards[key]}</p>
            </div>
          </li>
        ))}
      </ul>
    </>
  )
}
