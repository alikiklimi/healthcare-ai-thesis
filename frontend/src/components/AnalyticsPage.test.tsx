import { fireEvent, render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it, vi } from 'vitest'
import { formatters } from '../i18n/core'
import { analytics, type ForecastRow, verdict } from '../lib/analytics'

const { compact } = formatters('en')
import { AnalyticsPage } from './AnalyticsPage'

const COVID_DETAILS = 'Show details: Totals and forecast checks'

const row = (diff: number | null, lo: number | null, hi: number | null): ForecastRow => ({
  h: 1, model: 'x', n_origins: 10, mae_log: 0.1, mase: 1, diff_vs_naive: diff, lo, hi,
})

describe('analytics helpers', () => {
  it('classifies forecasts only by the bootstrap interval', () => {
    expect(verdict(row(null, null, null))).toBe('baseline')
    expect(verdict(row(0, 0, 0))).toBe('identical')
    expect(verdict(row(-0.05, -0.08, -0.01))).toBe('better')
    expect(verdict(row(0.05, 0.01, 0.08))).toBe('worse')
    expect(verdict(row(-0.05, -0.1, 0.02))).toBe('not distinguishable')
  })

  it('formats compact counts', () => {
    expect(compact(950)).toBe('950')
    expect(compact(241000)).toBe('241K')
    expect(compact(1_500_000)).toBe('1.5M')
  })
})

describe('AnalyticsPage', () => {
  it('shows the charts and the WHO citation first, totals one click away', async () => {
    render(<AnalyticsPage />)
    expect(screen.queryByRole('table')).not.toBeInTheDocument()
    expect(screen.getByText(new RegExp(analytics.covid.citation.slice(0, 20).replace(/[.*+?^${}()|[\]\\]/g, '\\$&'))))
      .toBeInTheDocument()
    await userEvent.click(screen.getByRole('button', { name: COVID_DETAILS }))
    expect(screen.getAllByRole('table')).toHaveLength(2)
    for (const c of analytics.covid.countries) {
      expect(screen.getByRole('img', { name: c.country })).toBeInTheDocument()
      expect(screen.getAllByText(c.total_cases.toLocaleString('en')).length).toBeGreaterThan(0)
    }
  })

  it('reads weeks with the keyboard and shows a tooltip', () => {
    render(<AnalyticsPage />)
    const c = analytics.covid.countries[0]
    const chart = screen.getByRole('img', { name: c.country })
    fireEvent.focus(chart)
    const last = c.weekly_cases_approx.at(-1)!
    expect(screen.getAllByRole('tooltip')[0]).toHaveTextContent(`≈ ${last.cases.toLocaleString('en')}`)
    fireEvent.keyDown(chart, { key: 'ArrowLeft' })
    const prev = c.weekly_cases_approx.at(-2)!
    expect(screen.getAllByRole('tooltip')[0]).toHaveTextContent(`≈ ${prev.cases.toLocaleString('en')}`)
    fireEvent.blur(chart)
    expect(screen.queryByRole('tooltip')).not.toBeInTheDocument()
  })

  it('switches the forecast table between countries', async () => {
    render(<AnalyticsPage />)
    await userEvent.click(screen.getByRole('button', { name: COVID_DETAILS }))
    const group = screen.getByRole('group', { name: 'Country' })
    for (const c of analytics.covid.countries) {
      const button = within(group).getByRole('button', { name: c.country })
      await userEvent.click(button)
      expect(button).toHaveAttribute('aria-pressed', 'true')
      expect(screen.getByText(`Forecast errors relative to naive for ${c.country}`)).toBeInTheDocument()
    }
    expect(screen.getAllByText('baseline').length).toBeGreaterThan(0)
  })

  it('shows every dataset, keeps suppressed bands suppressed and has a table view', async () => {
    render(<AnalyticsPage />)
    const group = screen.getByRole('group', { name: 'Dataset' })
    for (const d of analytics.age_bmi) {
      await userEvent.click(within(group).getByRole('button', { name: d.title.en }))
      expect(screen.getByText(new RegExp(`${d.rows.toLocaleString('en')} development rows`))).toBeInTheDocument()
      const suppressed = [...d.by_age, ...(d.by_bmi ?? [])].filter((b) => b.suppressed)
      for (const b of suppressed) expect(screen.getAllByLabelText(new RegExp(`^${b.band}: suppressed`)).length).toBeGreaterThan(0)
      if (!d.by_bmi) expect(screen.getByText('This dataset has no BMI variable.')).toBeInTheDocument()
    }
    await userEvent.click(screen.getByRole('button', { name: 'Show details: Bands as a table' }))
    expect(screen.getAllByRole('table').length).toBeGreaterThan(0)
  })

  it('draws the charts at once with reduced motion', () => {
    vi.spyOn(window, 'matchMedia').mockImplementation((q: string) => ({
      matches: q.includes('reduce'), media: q, onchange: null,
      addEventListener: () => {}, removeEventListener: () => {}, addListener: () => {}, removeListener: () => {}, dispatchEvent: () => false,
    }) as MediaQueryList)
    const { container } = render(<AnalyticsPage />)
    const figures = [...container.querySelectorAll('figure')]
    expect(figures.length).toBeGreaterThan(0)
    for (const f of figures) expect(f).toHaveAttribute('data-chart-drawn')
  })

  it('makes no claims about individuals', () => {
    const { container } = render(<AnalyticsPage />)
    expect(container.textContent).not.toMatch(/your risk|you have|diagnos/i)
    expect(container.textContent).toMatch(/not prevalence or anyone's risk/)
  })
})
