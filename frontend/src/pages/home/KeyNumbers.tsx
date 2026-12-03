import { useI18n } from '../../i18n/core'
import { CountUp } from '../../motion/CountUp'
import type { TopicColor } from '../../motion/Highlight'

const MARK: Record<TopicColor, string> = {
  yellow: 'bg-topic-yellow',
  green: 'bg-topic-green',
  salmon: 'bg-topic-salmon',
  blue: 'bg-topic-blue',
  pink: 'bg-topic-pink',
}

/** Counts reflect the committed project scope: 3 diabetes datasets, 7 models, HAM10000's 10,015 images, 1 final test. */
const NUMBERS = [
  { value: 3, key: 'datasets', color: 'green' },
  { value: 7, key: 'models', color: 'pink' },
  { value: 10015, key: 'images', color: 'salmon' },
  { value: 1, key: 'finalTest', color: 'yellow' },
] as const

export function KeyNumbers() {
  const { t, fmt } = useI18n()
  return (
    <dl className="grid grid-cols-2 gap-x-6 gap-y-8 border-y border-line py-8 sm:grid-cols-4">
      {NUMBERS.map(({ value, key, color }) => (
        <div key={key} className="flex flex-col-reverse gap-1">
          <dt className="flex items-center gap-2 font-mono text-xs text-muted">
            <span aria-hidden className={`size-2 ${MARK[color]}`} />
            {t.home.stats[key]}
          </dt>
          <dd>
            <CountUp value={value} format={fmt.int} className="chunky text-4xl tabular-nums sm:text-5xl" />
          </dd>
        </div>
      ))}
    </dl>
  )
}
