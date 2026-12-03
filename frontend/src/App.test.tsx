import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it, vi } from 'vitest'
import App from './App'
import type { ApiInfo } from './lib/types'

const info: ApiInfo = {
  name: 'Αλικάντζαρος API',
  version: '0.1.0',
  environment: 'test',
  disclaimer: 'Research prototype for a BSc dissertation. Not a medical device. Not for diagnosis.',
  modules: [
    { id: 'diabetes', title: 'Diabetes classification', description: 'Tabular.', status: 'planned', core: true },
    { id: 'covid', title: 'COVID-19 classification', description: 'Exploratory.', status: 'planned', core: false },
  ],
}

describe('App homepage', () => {
  it('shows the name and the non-diagnostic disclaimer', () => {
    vi.stubGlobal('fetch', vi.fn(() => new Promise(() => {})))
    render(<App />)
    expect(screen.getByRole('heading', { level: 1, name: 'Αλικάντζαρος' })).toBeInTheDocument()
    expect(screen.getByLabelText('Disclaimer')).toHaveTextContent(/not for medical use/i)
    expect(screen.getByText('Connecting…')).toBeInTheDocument()
  })

  it('renders modules from the backend when online', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(new Response(JSON.stringify(info))))
    render(<App />)
    expect(await screen.findByText('Diabetes classification')).toBeInTheDocument()
    expect(screen.getByText('COVID-19 classification')).toBeInTheDocument()
    expect(screen.getByRole('status')).toHaveTextContent('API online · v0.1.0')
    expect(fetch).toHaveBeenCalledWith('/api/v1/info', expect.anything())
  })

  it('explains how to start the backend when offline', async () => {
    vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new TypeError('Failed to fetch')))
    render(<App />)
    expect(await screen.findByText(/can’t reach the api/i)).toBeInTheDocument()
    expect(screen.getByRole('status')).toHaveTextContent('API offline')
  })

  it('switches to Greek and back, and remembers the choice', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(new Response(JSON.stringify(info))))
    const { unmount } = render(<App />)
    const group = screen.getByRole('group', { name: 'Language' })
    await userEvent.click(within(group).getByRole('button', { name: 'Ελληνικά' }))
    expect(document.documentElement.lang).toBe('el')
    expect(screen.getByLabelText('Αποποίηση ευθύνης')).toHaveTextContent(/όχι για ιατρική χρήση/i)
    expect(await screen.findByText('Ταξινόμηση διαβήτη')).toBeInTheDocument()
    expect(screen.getByRole('status')).toHaveTextContent('Το API λειτουργεί')
    expect(localStorage.getItem('lang')).toBe('el')

    unmount()
    render(<App />) // a new visit keeps the saved choice
    expect(screen.getByRole('group', { name: 'Γλώσσα' })).toBeInTheDocument()
    await userEvent.click(screen.getByRole('button', { name: 'English' }))
    expect(document.documentElement.lang).toBe('en')
    expect(screen.getByLabelText('Disclaimer')).toBeInTheDocument()
  })

  it('opens in Greek for a Greek browser', () => {
    vi.stubGlobal('fetch', vi.fn(() => new Promise(() => {})))
    vi.spyOn(navigator, 'languages', 'get').mockReturnValue(['el-GR', 'en'])
    render(<App />)
    expect(document.documentElement.lang).toBe('el')
    expect(screen.getByText('Σύνδεση…')).toBeInTheDocument()
  })

  it('has no English left on the page in Greek (apart from names, codes and units)', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(new Response(JSON.stringify(info))))
    localStorage.setItem('lang', 'el')
    const { container } = render(<App />)
    await screen.findByText('Ταξινόμηση διαβήτη')
    // Sentences of 4+ English words would mean a missed translation.
    const english = (container.textContent ?? '').match(/\b(?:[A-Za-z]+[ ,]+){4,}[A-Za-z]+/g) ?? []
    const allowed = /WHO Coronavirus|World Health Organization|uvicorn|More resources|Pima|BRFSS|codebook|Early Stage|Outcome/
    expect(english.filter((s) => !allowed.test(s))).toEqual([])
  })
})
