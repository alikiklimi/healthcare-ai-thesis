import { en, type Messages } from '../i18n/en'
import type { ImageMediaType } from './types'

/** Mirrors the backend defaults; the server re-checks everything (including the real content type). */
export const ACCEPTED_IMAGE_TYPES: readonly ImageMediaType[] = ['image/jpeg', 'image/png']
export const MAX_IMAGE_BYTES = 5 * 1024 * 1024

/** Quick client-side check so obviously wrong files never leave the browser. Returns an error or null. */
export function validateImageFile(
  file: Pick<File, 'type' | 'size'>,
  t: Messages['dermatology'] = en.dermatology,
): string | null {
  if (!(ACCEPTED_IMAGE_TYPES as readonly string[]).includes(file.type)) return t.wrongType
  if (file.size === 0) return t.empty
  if (file.size > MAX_IMAGE_BYTES) return t.tooLarge
  return null
}
