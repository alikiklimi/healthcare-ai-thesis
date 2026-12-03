import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it, vi } from 'vitest'
import App from '../App'
import { detectTheme } from './core'

describe('detectTheme', () => {
  it('prefers a saved choice', () => {
    expect(detectTheme('dark', false)).toBe('dark')
    expect(detectTheme('light', true)).toBe('light')
  })
  it('follows the system when nothing valid is saved', () => {
    expect(detectTheme(null, true)).toBe('dark')
    expect(detectTheme('weird', false)).toBe('light')
  })
})

describe('theme toggle', () => {
  it('switches to dark, remembers it, and is named in both languages', async () => {
    vi.stubGlobal('fetch', vi.fn(() => new Promise(() => {})))
    render(<App />)
    const toggle = screen.getByRole('button', { name: 'Dark mode' })
    expect(toggle).toHaveAttribute('aria-pressed', 'false')
    await userEvent.click(toggle)
    expect(document.documentElement.dataset.theme).toBe('dark')
    expect(localStorage.getItem('theme')).toBe('dark')
    expect(toggle).toHaveAttribute('aria-pressed', 'true')
    await userEvent.click(screen.getByRole('button', { name: /Ελληνικά/ }))
    expect(screen.getByRole('button', { name: 'Σκούρο θέμα' })).toHaveAttribute('aria-pressed', 'true')
  })

  it('starts dark when the system prefers dark and nothing is saved', () => {
    vi.stubGlobal('fetch', vi.fn(() => new Promise(() => {})))
    vi.spyOn(window, 'matchMedia').mockImplementation((q: string) => ({
      matches: q.includes('dark'), media: q, onchange: null,
      addEventListener: () => {}, removeEventListener: () => {}, addListener: () => {}, removeListener: () => {}, dispatchEvent: () => false,
    }) as MediaQueryList)
    render(<App />)
    expect(document.documentElement.dataset.theme).toBe('dark')
  })
})
