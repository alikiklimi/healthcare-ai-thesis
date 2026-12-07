import { type Dirent, readFileSync, readdirSync } from 'node:fs'
import { join } from 'node:path'
import { describe, expect, it } from 'vitest'
import { el } from './el'
import { en } from './en'
import { translateServer } from './server'

// Tests run from frontend/ (npm test); jsdom's import.meta.url is not a file URL.
const BACKEND = join(process.cwd(), '..', 'backend', 'app')

function pyFiles(dir: string): string[] {
  return readdirSync(dir, { withFileTypes: true }).flatMap((d: Dirent) =>
    d.isDirectory() ? pyFiles(join(dir, d.name)) : d.name.endsWith('.py') ? [join(dir, d.name)] : [],
  )
}

/** Every user-facing message the backend can send: error details, disclaimers, placeholder text. */
function backendMessages(): string[] {
  const pattern =
    /(?:ImageRejected\(\s*\d+,|detail=|DISCLAIMER\s*=\s*\(?|PLACEHOLDER_MESSAGE\s*=\s*\(?|MODEL_MESSAGE\s*=\s*\(?|MODEL_NAME\s*=\s*|"disclaimer":\s*\(|"name":\s*)((?:\s*f?"[^"\n]*")+)/g
  const out: string[] = []
  for (const file of pyFiles(BACKEND)) {
    for (const m of readFileSync(file, 'utf8').matchAll(pattern)) {
      const text = [...m[1].matchAll(/f?"([^"\n]*)"/g)].map((p) => p[1]).join('')
      if (text === 'rejected.detail' || text === '') continue
      out.push(text.replace(/\{[^}]+\}/g, '7')) // f-string placeholders → a sample number
    }
  }
  return out
}

describe('server messages', () => {
  const messages = backendMessages()

  it('finds the backend messages', () => {
    expect(messages.length).toBeGreaterThanOrEqual(15)
    expect(messages).toContain('The file could not be read as an image.')
  })

  it('has a Greek version of every backend message', () => {
    const missing = messages.filter((m) => m !== en.disclaimer && !/^[\w.-]+$/.test(m) && translateServer(m, el) === m)
    expect(missing).toEqual([])
  })

  it('the backend disclaimer is the one the app shows', () => {
    expect(messages).toContain(en.disclaimer)
  })

  it('leaves English as sent and shows unknown text unchanged', () => {
    expect(translateServer('The image must be at most 5 MB.', en)).toBe('The image must be at most 5 MB.')
    expect(translateServer('The image must be at most 5 MB.', el)).toBe('Η εικόνα πρέπει να είναι έως 5 MB.')
    expect(translateServer('Something new', el)).toBe('Something new')
  })
})
