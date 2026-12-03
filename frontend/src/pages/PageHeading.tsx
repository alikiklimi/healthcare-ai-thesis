/**
 * The page's h1. It receives focus after a page change (tabIndex -1, see App), so screen readers
 * announce the new page; the focus outline is hidden because it is not a control.
 */
export function PageHeading({ title, lead }: { title: string; lead?: string }) {
  return (
    <div className="max-w-2xl">
      <h1 id="page-title" tabIndex={-1} className="font-display text-4xl font-semibold tracking-tight text-balance focus:outline-none sm:text-5xl">
        {title}
      </h1>
      {lead && <p className="mt-4 text-lg leading-relaxed text-muted text-pretty">{lead}</p>}
    </div>
  )
}
