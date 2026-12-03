import { type ReactNode, useRef, useState } from 'react'
import { TOPIC_ICONS } from './icons'

type Props = {
  onFile: (file: File | null) => void
  disabled: boolean
  invalid: boolean
  describedBy?: string
  accept: string
  title: string
  hint: ReactNode
}

/**
 * A large drop area that is also the file picker's label: dropping a file and choosing one
 * both call `onFile`, so validation and errors are identical. Only the first file is used.
 */
export function DropZone({ onFile, disabled, invalid, describedBy, accept, title, hint }: Props) {
  const [dragging, setDragging] = useState(false)
  // dragenter/dragleave also fire for the zone's own icon and text; count them so only leaving the zone clears it.
  const depth = useRef(0)

  function over(event: React.DragEvent) {
    event.preventDefault()
    if (!disabled) setDragging(true)
  }
  function enter(event: React.DragEvent) {
    depth.current += 1
    over(event)
  }
  function leave() {
    depth.current = Math.max(0, depth.current - 1)
    if (depth.current === 0) setDragging(false)
  }
  function drop(event: React.DragEvent) {
    event.preventDefault()
    depth.current = 0
    setDragging(false)
    if (disabled) return
    onFile(event.dataTransfer?.files?.[0] ?? null)
  }

  return (
    <label
      data-dragging={dragging || undefined}
      onDragEnter={enter}
      onDragOver={over}
      onDragLeave={leave}
      onDrop={drop}
      className={`flex min-h-56 flex-col items-center justify-center gap-3 rounded-[18px] border-2 border-dashed px-6 py-10 text-center transition-colors duration-150 focus-within:outline-2 focus-within:outline-offset-2 focus-within:outline-ink ${
        disabled ? 'cursor-not-allowed border-line opacity-60' : 'border-line hover:border-ink'
      } ${dragging ? 'border-ink bg-topic-salmon/30 motion-safe:animate-[breathe_1.6s_ease-in-out_infinite]' : 'bg-canvas'} ${invalid ? 'border-danger' : ''}`}
    >
      <span aria-hidden className="grid size-14 place-items-center rounded-full bg-topic-salmon text-on-topic">
        <svg viewBox="0 0 32 32" className="size-8">
          {TOPIC_ICONS.dermatology}
        </svg>
      </span>
      <span className="font-display text-lg font-semibold">{title}</span>
      <span className="text-sm text-muted">{hint}</span>
      <input
        type="file"
        accept={accept}
        disabled={disabled}
        aria-invalid={invalid}
        aria-describedby={describedBy}
        onChange={(event) => onFile(event.target.files?.[0] ?? null)}
        className="sr-only"
      />
    </label>
  )
}
