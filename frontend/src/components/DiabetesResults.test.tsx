import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it } from 'vitest'
import { formatters } from '../i18n/core'
import { en } from '../i18n/en'
import { diabetesResults, direction } from '../lib/diabetesResults'
import { DiabetesResults } from './DiabetesResults'

const formatInterval = formatters('en').interval
const DETAILS = 'Show details: Test results, decision rules and explanations'
const directionLabel = (rho: number | null) => en.results[direction(rho)]

describe('formatting helpers', () => {
  it('formats intervals and directions', () => {
    expect(formatInterval({ point: 0.4327, lo: 0.421, hi: 0.4449 })).toBe('0.433 [0.421, 0.445]')
    expect(formatInterval({ point: 0.027, lo: 0.021, hi: 0.032 }, true)).toBe('+0.027 [+0.021, +0.032]')
    expect(formatInterval(null)).toBe('—')
    expect(directionLabel(0.95)).toMatch(/higher score/)
    expect(directionLabel(-0.96)).toMatch(/lower score/)
    expect(directionLabel(0.1)).toBe('mixed')
    expect(directionLabel(null)).toBe('mixed')
  })
})

describe('DiabetesResults', () => {
  it('shows the committed results for each dataset, one at a time', async () => {
    render(<DiabetesResults />)
    expect(screen.getByText(/must not be compared across datasets/i)).toBeInTheDocument()
    const tabs = screen.getAllByRole('tab')
    expect(tabs).toHaveLength(diabetesResults.datasets.length)
    await userEvent.click(screen.getByRole('button', { name: DETAILS }))

    for (const d of diabetesResults.datasets) {
      await userEvent.click(screen.getByRole('tab', { name: d.title.en }))
      const panel = screen.getByRole('tabpanel')
      const selected = d.models.find((m) => m.selected)!
      expect(within(panel).getByText('selected by CV')).toBeInTheDocument()
      expect(within(panel).getAllByText(formatInterval(selected.pr_auc)).length).toBeGreaterThan(0)
      expect(within(panel).getByText(d.top_features[0].feature)).toBeInTheDocument()
      if (d.caveat) expect(within(panel).getByText(d.caveat.en)).toBeInTheDocument()
    }
  })

  it('leads with a one-line summary and keeps the tables one click away', async () => {
    render(<DiabetesResults />)
    expect(screen.getByRole('tabpanel')).toHaveTextContent('Selected model: Gradient boosting · PR-AUC 0.433 [0.421, 0.445] (no-skill 0.139)')
    expect(screen.queryByRole('table')).not.toBeInTheDocument()
    await userEvent.click(screen.getByRole('button', { name: DETAILS }))
    expect(screen.getAllByRole('table')).toHaveLength(2)
  })

  it('keeps the details open across dataset tabs, and the Pima caveat visible without opening anything', async () => {
    render(<DiabetesResults />)
    const pima = diabetesResults.datasets.find((d) => d.caveat)!
    await userEvent.click(screen.getByRole('tab', { name: pima.title.en }))
    expect(screen.getByText(pima.caveat!.en)).toBeInTheDocument() // while the details are still closed
    await userEvent.click(screen.getByRole('button', { name: DETAILS }))
    await userEvent.click(screen.getAllByRole('tab')[0])
    expect(screen.getAllByRole('table')).toHaveLength(2)
  })

  it('never shows percentages or risk wording', () => {
    const { container } = render(<DiabetesResults />)
    // The only percentage allowed is the label of the 95% confidence intervals.
    expect(container.textContent!.replaceAll('95%', '')).not.toMatch(/%|risk of|you have/i)
  })
})
