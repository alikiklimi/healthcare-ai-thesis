import type { TopicColor } from '../motion/Highlight'

const BG: Record<TopicColor, string> = {
  yellow: 'bg-topic-yellow',
  green: 'bg-topic-green',
  salmon: 'bg-topic-salmon',
  blue: 'bg-topic-blue',
  pink: 'bg-topic-pink',
}
const h1 = 'font-display text-4xl font-semibold tracking-tight text-balance hyphens-auto focus:outline-none sm:text-5xl'

/**
 * The page's h1. It receives focus after a page change (tabIndex -1, see App), so screen readers
 * announce the new page. With a topic colour it sits in a coloured block; text on it stays dark ink.
 */
export function PageHeading({ title, lead, color }: { title: string; lead?: string; color?: TopicColor }) {
  if (!color) {
    return (
      <div className="max-w-2xl">
        <h1 id="page-title" tabIndex={-1} className={h1}>
          {title}
        </h1>
        {lead && <p className="mt-4 text-lg leading-relaxed text-muted text-pretty">{lead}</p>}
      </div>
    )
  }
  return (
    <div className={`rounded-[18px] px-6 py-8 text-on-topic sm:px-10 sm:py-10 ${BG[color]}`}>
      <h1 id="page-title" tabIndex={-1} className={`${h1} chunky`}>
        {title}
      </h1>
      {lead && <p className="mt-3 max-w-2xl text-lg leading-relaxed text-pretty">{lead}</p>}
    </div>
  )
}
