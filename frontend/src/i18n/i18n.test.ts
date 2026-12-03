import { describe, expect, it } from 'vitest'
import { detectLang, formatters } from './core'
import { el } from './el'
import { en } from './en'

type Leaf = [path: string, value: unknown]

function leaves(obj: unknown, path = ''): Leaf[] {
  if (obj && typeof obj === 'object' && !Array.isArray(obj)) {
    return Object.entries(obj).flatMap(([k, v]) => leaves(v, path ? `${path}.${k}` : k))
  }
  if (Array.isArray(obj)) return obj.flatMap((v, i) => leaves(v, `${path}[${i}]`))
  return [[path, obj]]
}

/** Renders a leaf with sample arguments so functions can be compared too. */
const render = (v: unknown) => (typeof v === 'function' ? (v as (...a: string[]) => string)('A', 'B', 'C', 'D', 'E') : v)

// Texts that are legitimately the same in both languages (codes, names, units).
const SAME = new Set(['diabetesDemo.fields.BMI', 'modules.catalogue.explainability[1]', 'pages.docTitle', 'about.datasets.ham.name'])

describe('dictionaries', () => {
  const enLeaves = new Map(leaves(en))
  const elLeaves = new Map(leaves(el))

  it('have exactly the same keys', () => {
    expect([...elLeaves.keys()].sort()).toEqual([...enLeaves.keys()].sort())
  })

  it('have no empty or untranslated Greek text', () => {
    const untranslated = [...enLeaves].filter(([k, v]) => !SAME.has(k) && render(v) === render(elLeaves.get(k)))
    expect(untranslated.map(([k]) => k)).toEqual([])
    for (const [k, v] of elLeaves) expect(String(render(v)).trim(), k).not.toBe('')
  })

  it('functions use every argument they are given', () => {
    for (const [k, v] of elLeaves) {
      if (typeof v !== 'function') continue
      const args = ['«1»', '«2»', '«3»', '«4»', '«5»'].slice(0, v.length)
      const text = (v as (...a: string[]) => string)(...args)
      for (const a of args) expect(text, k).toContain(a)
    }
  })

  it('never promise a diagnosis or a risk in Greek either', () => {
    const all = [...elLeaves.values()].map((v) => String(render(v))).join(' ')
    expect(all).not.toMatch(/ο κίνδυνός σας|έχετε διαβήτη|διάγνωση σας/i)
  })
})

describe('detectLang', () => {
  it('prefers a saved choice, then the browser, then English', () => {
    expect(detectLang('el', ['en-US'])).toBe('el')
    expect(detectLang('en', ['el-GR'])).toBe('en')
    expect(detectLang(null, ['el-GR', 'en'])).toBe('el')
    expect(detectLang(null, ['de-DE', 'el'])).toBe('el')
    expect(detectLang(null, ['de-DE', 'en-GB', 'el'])).toBe('en')
    expect(detectLang('fr', ['fr-FR'])).toBe('en')
  })
})

describe('formatters', () => {
  it('use Greek conventions in Greek', () => {
    const f = formatters('el')
    expect(f.num(0.7322)).toBe('0,732')
    expect(f.int(253680)).toBe('253.680')
    expect(f.pct(0.348, 1)).toBe('34,8%')
    expect(f.interval({ point: 0.027, lo: -0.01, hi: 0.032 }, true)).toBe('+0,027 [-0,010, +0,032]')
    expect(f.date('2026-12-03')).toBe('3 Δεκ 2026')
  })

  it('keep the English formats', () => {
    const f = formatters('en')
    expect(f.num(0.7322)).toBe('0.732')
    expect(f.int(253680)).toBe('253,680')
    expect(f.compact(241000)).toBe('241K')
    expect(f.date('2026-12-03')).toBe('3 Dec 2026')
  })
})
