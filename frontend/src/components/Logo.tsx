/** Brand mark: a round dark face with a yellow "Μ" brow and two eyes, a nod to the folklore αλικάντζαρος. */
export function Logo({ className = 'size-[30px]' }: { className?: string }) {
  return (
    <svg viewBox="0 0 32 32" aria-hidden="true" className={className}>
      <circle cx="16" cy="16" r="15" fill="var(--color-ink)" />
      <path d="M9 22 L13 10 L16 16 L19 10 L23 22" stroke="var(--color-topic-yellow)" strokeWidth={2.4} fill="none" strokeLinejoin="round" strokeLinecap="round" />
      <circle cx="12.5" cy="7.5" r="1.4" fill="var(--color-topic-yellow)" />
      <circle cx="19.5" cy="7.5" r="1.4" fill="var(--color-topic-yellow)" />
    </svg>
  )
}
