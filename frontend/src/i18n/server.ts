import { en, type Messages } from './en'

/**
 * Messages that arrive in English from the backend, the static demo or the API client,
 * mapped to the active dictionary. Unknown text is shown unchanged (never hidden).
 * `server.test.ts` checks that every message the backend can send is listed here.
 */
type Rule = [RegExp, (t: Messages['server'], m: RegExpMatchArray) => string]

const exact = (text: string, pick: (t: Messages['server']) => string): Rule => [
  new RegExp(`^${text.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}$`),
  (t) => pick(t),
]

const s = en.server
const RULES: Rule[] = [
  ...(
    [
      'unreachable', 'outOfRange', 'demoModelMissing', 'demoModelMalformed', 'modelUnavailable',
      'd5Unavailable', 'onlyJpegPng', 'typeMismatch', 'emptyUpload', 'animated', 'tooLargeToProcess', 'unreadable',
      'damaged', 'd5Disclaimer', 'staticDisclaimer', 'exp0Disclaimer', 'dermDisclaimer', 'placeholder',
      'placeholderModel', 'modelName', 'modelMessage', 'dermModelMismatch', 'dermModelMissing',
    ] as const
  ).map((key) => exact(s[key], (t) => t[key])),
  [/^Request failed with (\d+)$/, (t, m) => t.requestFailed(m[1])],
  [/^The image must be at most (\d+) MB\.$/, (t, m) => t.imageTooLarge(m[1])],
  [/^Image dimensions must be between (\d+) and (\d+) pixels per side\.$/, (t, m) => t.dimensions(m[1], m[2])],
]

export function translateServer(text: string, t: Messages): string {
  for (const [pattern, render] of RULES) {
    const m = text.match(pattern)
    if (m) return render(t.server, m)
  }
  return text
}
