import { useI18n } from '../../i18n/core'
import { TOPIC_ICONS } from '../../components/icons'
import { href, type Route } from '../../lib/router'

type Key = 'diabetes' | 'dermatology' | 'analytics'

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
                {TOPIC_ICONS[key]}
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
