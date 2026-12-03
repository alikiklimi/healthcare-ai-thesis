import type { ReactNode } from 'react'

const stroke = { fill: 'none', stroke: 'currentColor', strokeWidth: 2, strokeLinecap: 'round', strokeLinejoin: 'round' } as const

/** Simple line icons drawn for this site: a drop, a lesion, a chart line. */
export const TOPIC_ICONS: Record<'diabetes' | 'dermatology' | 'analytics', ReactNode> = {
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
