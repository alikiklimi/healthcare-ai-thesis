import { render, screen } from '@testing-library/react'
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
})
