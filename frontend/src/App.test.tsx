import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { StrictMode } from 'react'
import { describe, expect, it, vi } from 'vitest'
import App from './App'
import { en } from './i18n/en'
import type { ApiInfo } from './lib/types'

const info: ApiInfo = {
  name: 'Αλικάντζαρος API',
  version: '0.1.0',
  environment: 'test',
  disclaimer: 'Research prototype for a BSc dissertation. Not a medical device. Not for diagnosis.',
  modules: [
    { id: 'diabetes', title: 'Diabetes classification', description: 'Tabular.', status: 'planned', core: true },
    { id: 'explainability', title: 'Explainability', description: 'SHAP.', status: 'available', core: true },
    { id: 'forecasting', title: 'Time-series forecasting', description: 'WHO.', status: 'available', core: false },
    { id: 'covid', title: 'COVID-19 classification', description: 'Exploratory.', status: 'deferred', core: false },
  ],
}

describe('App homepage', () => {
  it('leads with a plain question, the brand and one non-diagnostic notice', () => {
    vi.stubGlobal('fetch', vi.fn(() => new Promise(() => {})))
    render(<App />)
    expect(screen.getByRole('heading', { level: 1, name: 'Can AI read health data?' })).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Αλικάντζαρος' })).toHaveAttribute('href', '#/')
    expect(screen.getAllByLabelText('Disclaimer')).toHaveLength(1)
    expect(screen.getByLabelText('Disclaimer')).toHaveTextContent(/not for medical use/i)
    expect(screen.getByText('Connecting…')).toBeInTheDocument()
  })

  it('asks the same question in Greek, with Greek number formats', async () => {
    vi.stubGlobal('fetch', vi.fn(() => new Promise(() => {})))
    localStorage.setItem('lang', 'el')
    render(<App />)
    expect(screen.getByRole('heading', { level: 1, name: 'Μπορεί η τεχνητή νοημοσύνη να διαβάσει δεδομένα υγείας;' })).toBeInTheDocument()
    expect(screen.getAllByText('10.015').length).toBeGreaterThan(0)
    expect(screen.getByText('ΔΜΣ 28,5')).toBeInTheDocument()
  })

  it('draws the home card bar as a striped illustration, unlike a real score', () => {
    vi.stubGlobal('fetch', vi.fn(() => new Promise(() => {})))
    const { container } = render(<App />)
    expect(container.querySelector('[data-card-bar]')).toHaveAttribute('data-illustration')
  })

  it('offers the two main actions', async () => {
    vi.stubGlobal('fetch', vi.fn(() => new Promise(() => {})))
    Element.prototype.scrollIntoView = vi.fn()
    render(<App />)
    expect(screen.getByRole('link', { name: 'Try the model' })).toHaveAttribute('href', '#/diabetes')
    await userEvent.click(screen.getByRole('button', { name: 'How it works' }))
    expect(screen.getByRole('heading', { name: 'How it works, in three steps' })).toHaveFocus()
    expect(Element.prototype.scrollIntoView).toHaveBeenCalled()
  })

  it('shows the key numbers and an illustration card with no invented score', () => {
    vi.stubGlobal('fetch', vi.fn(() => new Promise(() => {})))
    render(<App />)
    expect(screen.getAllByText('10,015').length).toBeGreaterThan(0)
    const card = screen.getByRole('figure', { name: /Diabetes model · Pima/ })
    expect(card).toHaveTextContent('not a probability')
    expect(card).toHaveTextContent('Illustration. Try it for a real score.')
    expect(card.textContent).not.toMatch(/\b0[.,]\d/)
  })

  it('renders modules from the backend when online', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(new Response(JSON.stringify(info))))
    render(<App />)
    expect(await screen.findByText('Diabetes classification')).toBeInTheDocument()
    expect(screen.getByText('COVID-19 classification')).toBeInTheDocument()
    expect(screen.getByText('COVID-19 classification').closest('li')).toHaveTextContent('Deferred')
    expect(screen.getByRole('status')).toHaveTextContent('API online · v0.1.0')
    expect(fetch).toHaveBeenCalledWith('/api/v1/info', expect.anything())
  })

  it('links each module to the page where it can be seen; a deferred one has no link', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(new Response(JSON.stringify(info))))
    render(<App />)
    expect(await screen.findByRole('link', { name: 'Diabetes classification' })).toHaveAttribute('href', '#/diabetes')
    expect(screen.getByRole('link', { name: 'Explainability' })).toHaveAttribute('href', '#/diabetes')
    expect(screen.getByText('Explainability').closest('li')).toHaveTextContent('“Show details”')
    expect(screen.getByRole('link', { name: 'Time-series forecasting' })).toHaveAttribute('href', '#/analytics')
    expect(screen.queryByRole('link', { name: 'COVID-19 classification' })).not.toBeInTheDocument()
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
    await userEvent.click(within(group).getByRole('button', { name: /Ελληνικά/ }))
    expect(document.documentElement.lang).toBe('el')
    expect(screen.getByLabelText('Αποποίηση ευθύνης')).toHaveTextContent(/όχι για ιατρική χρήση/i)
    expect(await screen.findByText('Ταξινόμηση διαβήτη')).toBeInTheDocument()
    expect(screen.getByText('Ταξινόμηση COVID-19').closest('li')).toHaveTextContent('Σε αναμονή')
    expect(screen.getByRole('status')).toHaveTextContent('Το API λειτουργεί')
    expect(localStorage.getItem('lang')).toBe('el')

    unmount()
    render(<App />) // a new visit keeps the saved choice
    expect(screen.getByRole('group', { name: 'Γλώσσα' })).toBeInTheDocument()
    await userEvent.click(screen.getByRole('button', { name: /English/ }))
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

  it.each(['#/', '#/diabetes', '#/dermatology', '#/analytics', '#/about', '#/nowhere'])(
    'has no English left on %s in Greek (apart from names, codes and units)',
    async (hash) => {
      vi.stubGlobal('fetch', vi.fn().mockResolvedValue(new Response(JSON.stringify(info))))
      localStorage.setItem('lang', 'el')
      window.location.hash = hash
      const { container } = render(<App />)
      if (hash === '#/') await screen.findByText('Ταξινόμηση διαβήτη')
      // Sentences of 4+ English words would mean a missed translation.
      const english = (container.textContent ?? '').match(/\b(?:[A-Za-z]+[ ,]+){4,}[A-Za-z]+/g) ?? []
      const allowed = /WHO Coronavirus|World Health Organization|uvicorn|More resources|Pima|BRFSS|codebook|Early Stage|Outcome/
      expect(english.filter((s) => !allowed.test(s))).toEqual([])
    },
  )
})

describe('pages and navigation', () => {
  it('the compact language switch keeps its visible text in the accessible name (WCAG 2.5.3)', () => {
    vi.stubGlobal('fetch', vi.fn(() => new Promise(() => {})))
    render(<App />)
    const greek = screen.getByRole('button', { name: /Ελληνικά/ })
    expect(greek).toHaveTextContent(/^ΕΛ/)
    expect(greek).toHaveAccessibleName(expect.stringContaining('ΕΛ'))
    expect(screen.getByRole('button', { name: /English/ })).toHaveAccessibleName(expect.stringContaining('EN'))
  })

  it('marks the current page in the menu with a sliding indicator', () => {
    vi.stubGlobal('fetch', vi.fn(() => new Promise(() => {})))
    window.location.hash = '#/analytics'
    render(<App />)
    const current = within(screen.getByRole('navigation', { name: 'Main' })).getByRole('link', { current: 'page' })
    expect(current).toHaveTextContent('Analytics')
    expect(current.querySelector('[data-nav-indicator]')).not.toBeNull()
  })

  it.each([
    ['#/diabetes', 'Diabetes', 'diabetes-demo-title'],
    ['#/dermatology', 'Dermatology', 'dermatology-demo-title'],
    ['#/analytics', 'Analytics', 'analytics-title'],
    ['#/about', 'About & method', 'about-method'],
  ])('opens %s directly, with its own title and content', async (hash, name, sectionId) => {
    vi.stubGlobal('fetch', vi.fn(() => new Promise(() => {})))
    window.location.hash = hash
    const { container } = render(<App />)
    expect(await screen.findByRole('heading', { level: 1, name })).toBeInTheDocument()
    expect(container.querySelector(`#${sectionId}`)).not.toBeNull()
    expect(document.title).toBe(`${name} · Αλικάντζαρος`)
    expect(screen.getByRole('link', { name, current: 'page' })).toBeInTheDocument()
    expect(screen.getByLabelText('Disclaimer')).toBeInTheDocument()
  })

  it('moves between pages from the menu and focuses the new heading', async () => {
    vi.stubGlobal('fetch', vi.fn(() => new Promise(() => {})))
    render(<App />)
    expect(screen.queryByRole('heading', { level: 1, name: 'Diabetes' })).toBeNull()
    const menu = screen.getByRole('navigation', { name: 'Main' })
    await userEvent.click(within(menu).getByRole('link', { name: 'Diabetes' }))
    const heading = await screen.findByRole('heading', { level: 1, name: 'Diabetes' })
    expect(heading).toHaveFocus()
    expect(window.location.hash).toBe('#/diabetes')
    expect(within(menu).getByRole('link', { name: 'Diabetes' })).toHaveAttribute('aria-current', 'page')
    expect(within(menu).getByRole('link', { name: 'Home' })).not.toHaveAttribute('aria-current')
  })

  it('does not move focus on first load, even under StrictMode', async () => {
    vi.stubGlobal('fetch', vi.fn(() => new Promise(() => {})))
    window.location.hash = '#/diabetes'
    render(<StrictMode><App /></StrictMode>)
    expect(await screen.findByRole('heading', { level: 1, name: 'Diabetes' })).not.toHaveFocus()
    expect(document.body).toHaveFocus()
  })

  it('about page states the limits and the data in both languages, without a "How it was built" section', async () => {
    vi.stubGlobal('fetch', vi.fn(() => new Promise(() => {})))
    window.location.hash = '#/about'
    render(<App />)
    expect(await screen.findByRole('heading', { level: 2, name: 'Limits' })).toBeInTheDocument()
    expect(screen.getByRole('region', { name: 'Datasets used by the prototype' })).toHaveTextContent('253,680 rows')
    expect(screen.queryByRole('heading', { name: 'How it was built' })).not.toBeInTheDocument()
    expect(screen.queryByText(/AI coding assistant/)).not.toBeInTheDocument()
    expect(screen.getByRole('link', { name: /How to reproduce/ })).toHaveAttribute('href', expect.stringContaining('REPRODUCE.md'))
    await userEvent.click(screen.getByRole('button', { name: /Ελληνικά/ }))
    expect(screen.getByRole('heading', { level: 1, name: 'Σχετικά & μέθοδος' })).toBeInTheDocument()
    expect(screen.getByRole('region', { name: 'Σύνολα δεδομένων που χρησιμοποιεί το πρωτότυπο' })).toHaveTextContent('253.680 γραμμές')
    expect(screen.queryByRole('heading', { name: 'Πώς κατασκευάστηκε' })).not.toBeInTheDocument()
  })

  it('about page uses the new layout with the same facts', async () => {
    vi.stubGlobal('fetch', vi.fn(() => new Promise(() => {})))
    window.location.hash = '#/about'
    render(<App />)
    expect((await screen.findByRole('heading', { level: 1, name: 'About & method' })).closest('.bg-topic-yellow')).not.toBeNull()
    const method = screen.getByRole('region', { name: en.about.methodTitle })
    for (const word of ['split', 'compare', 'check']) expect(within(method).getByText(word)).toBeInTheDocument()
    const steps = within(method).getAllByRole('listitem')
    expect(steps.map((li) => li.textContent)).toEqual(en.about.method.map((m, i) => `${i + 1}${m.title}${m.body}`))
    const cards = screen.getByRole('list', { name: en.about.dataCaption })
    expect(within(cards).getAllByRole('listitem')).toHaveLength(5)
    expect(within(cards).getAllByRole('listitem')[0]).toHaveTextContent(en.about.datasets.pima.name)
    expect(within(cards).getAllByRole('listitem')[0]).toHaveTextContent('768')
  })

  it('shows a not-found page for an unknown address, in both languages', async () => {
    vi.stubGlobal('fetch', vi.fn(() => new Promise(() => {})))
    window.location.hash = '#/nowhere'
    render(<App />)
    expect(screen.getByRole('heading', { level: 1, name: 'Page not found' })).toBeInTheDocument()
    expect(document.title).toBe('Page not found · Αλικάντζαρος')
    await userEvent.click(screen.getByRole('button', { name: /Ελληνικά/ }))
    expect(screen.getByRole('heading', { level: 1, name: 'Η σελίδα δεν βρέθηκε' })).toBeInTheDocument()
    expect(document.title).toBe('Η σελίδα δεν βρέθηκε · Αλικάντζαρος')
  })

  it('skip link focuses the main content without changing the page address', async () => {
    vi.stubGlobal('fetch', vi.fn(() => new Promise(() => {})))
    window.location.hash = '#/analytics'
    render(<App />)
    await screen.findByRole('heading', { level: 1, name: 'Analytics' })
    await userEvent.click(screen.getByRole('link', { name: 'Skip to main content' }))
    expect(document.getElementById('main')).toHaveFocus()
    expect(window.location.hash).toBe('#/analytics')
  })

  it('gives inner pages a header in their topic colour', async () => {
    vi.stubGlobal('fetch', vi.fn(() => new Promise(() => {})))
    window.location.hash = '#/diabetes'
    render(<App />)
    expect((await screen.findByRole('heading', { level: 1, name: 'Diabetes' })).closest('.bg-topic-green')).not.toBeNull()
  })
})
