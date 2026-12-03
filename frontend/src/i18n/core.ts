import { createContext, useContext } from 'react'
import { el } from './el'
import { en, type Messages } from './en'

export type Lang = 'en' | 'el'
export const LANGS: readonly Lang[] = ['el', 'en']
export const DICTIONARIES: Record<Lang, Messages> = { en, el }
const LOCALE: Record<Lang, string> = { en: 'en-GB', el: 'el-GR' }
export const STORAGE_KEY = 'lang'

/** Text that generated data carry in both languages. */
export type Bilingual = Record<Lang, string>

/** Saved choice first, then the browser's preferred languages, then English. */
export function detectLang(
  saved: string | null = safeStorage()?.getItem(STORAGE_KEY) ?? null,
  preferred: readonly string[] = typeof navigator === 'undefined' ? [] : navigator.languages ?? [navigator.language],
): Lang {
  if (saved === 'en' || saved === 'el') return saved
  for (const tag of preferred) {
    const base = tag.toLowerCase().split('-')[0]
    if (base === 'el') return 'el'
    if (base === 'en') return 'en'
  }
  return 'en'
}

export function safeStorage(): Storage | null {
  try {
    return typeof localStorage === 'undefined' ? null : localStorage
  } catch {
    return null // storage can be blocked (privacy settings); the app still works
  }
}

/** Number, percentage, date and interval formats for one language. */
export function formatters(lang: Lang) {
  const locale = LOCALE[lang]
  const cache = new Map<string, Intl.NumberFormat>()
  const nf = (digits: number, signed = false) => {
    const key = `${digits}${signed}`
    if (!cache.has(key)) {
      cache.set(key, new Intl.NumberFormat(locale, {
        minimumFractionDigits: digits,
        maximumFractionDigits: digits,
        signDisplay: signed ? 'exceptZero' : 'auto',
      }))
    }
    return cache.get(key)!
  }
  // en-GB writes 241k; keep the conventional 241K for English axis labels.
  const compactNf = new Intl.NumberFormat(lang === 'en' ? 'en-US' : locale, { notation: 'compact', maximumFractionDigits: 1 })
  const num = (x: number, digits = 3, signed = false) => nf(digits, signed).format(x)
  return {
    locale,
    num,
    int: (n: number) => nf(0).format(n),
    pct: (x: number, digits = 1) => `${num(100 * x, digits)}%`,
    compact: (n: number) => compactNf.format(n),
    date: (iso: string) =>
      new Date(`${iso}T00:00:00Z`).toLocaleDateString(locale, {
        day: 'numeric',
        month: 'short',
        year: 'numeric',
        timeZone: 'UTC',
      }),
    /** "0.433 [0.421, 0.445]"; null → "—". */
    interval: (m: { point: number; lo: number | null; hi: number | null } | null, signed = false) => {
      if (!m) return '—'
      const f = (x: number) => num(x, 3, signed)
      return m.lo === null || m.hi === null ? f(m.point) : `${f(m.point)} [${f(m.lo)}, ${f(m.hi)}]`
    },
  }
}

export type Formatters = ReturnType<typeof formatters>

export interface I18n {
  lang: Lang
  setLang: (lang: Lang) => void
  t: Messages
  fmt: Formatters
  /** Pick the active language from generated bilingual text (plain strings pass through). */
  tx: (text: Bilingual | string | null | undefined) => string
}

export function make(lang: Lang, setLang: (l: Lang) => void): I18n {
  return {
    lang,
    setLang,
    t: DICTIONARIES[lang],
    fmt: formatters(lang),
    tx: (text) => (text == null ? '' : typeof text === 'string' ? text : text[lang]),
  }
}

// Without a provider (unit tests of single components) everything is English.
export const I18nContext = createContext<I18n>(make('en', () => {}))

export function useI18n(): I18n {
  return useContext(I18nContext)
}
