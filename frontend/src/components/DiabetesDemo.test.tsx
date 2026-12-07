import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it, vi } from 'vitest'
import { FIELDS, validateField } from '../lib/diabetesForm'
import { DiabetesDemo } from './DiabetesDemo'
import { ScoreBar } from './ScoreBar'

const prediction = {
  predicted_class: 1,
  positive_class_score: 0.734,
  model_name: 'Pima Logistic Regression (D5)',
  model_version: 'd5-test',
  disclaimer: 'Research prototype. Not for diagnosis.',
}

const spec = (key: string) => FIELDS.find((f) => f.key === key)!
const submit = () => screen.getByRole('button', { name: /run research model/i })

describe('validateField', () => {
  it('rejects empty, non-numeric, out-of-range and non-integer values', () => {
    expect(validateField(spec('Glucose'), '')).toBe('Required')
    expect(validateField(spec('Glucose'), '   ')).toBe('Required')
    expect(validateField(spec('Glucose'), '301')).toMatch(/between 0 and 300/)
    expect(validateField(spec('Age'), '20')).toMatch(/between 21 and 120/)
    expect(validateField(spec('Age'), '35.5')).toBe('Must be a whole number')
    expect(validateField(spec('BMI'), '28.5')).toBeNull()
    expect(validateField(spec('Glucose'), '0')).toBeNull()
  })
})

describe('DiabetesDemo', () => {
  it('posts the parsed values through the API client and shows a score, not a percentage', async () => {
    const fetchMock = vi.fn().mockResolvedValue(new Response(JSON.stringify(prediction)))
    vi.stubGlobal('fetch', fetchMock)
    render(<DiabetesDemo />)

    await userEvent.click(submit())

    expect(await screen.findByText('0.73')).toBeInTheDocument()
    expect(screen.getByRole('meter', { name: /not a probability/ })).toHaveAttribute('aria-valuenow', '0.734')
    expect(screen.getByText(/not a probability or a risk estimate/i)).toBeInTheDocument()
    expect(screen.queryByText(/%/)).not.toBeInTheDocument()
    expect(screen.getByText(prediction.disclaimer)).toBeInTheDocument()

    const [url, init] = fetchMock.mock.calls[0]
    expect(url).toBe('/api/v1/diabetes/d5/predict')
    expect(init.method).toBe('POST')
    expect(JSON.parse(init.body)).toEqual({
      Pregnancies: 2,
      Glucose: 135,
      BloodPressure: 78,
      SkinThickness: 25,
      Insulin: 110,
      BMI: 28.5,
      DiabetesPedigreeFunction: 0.45,
      Age: 35,
    })
  })

  it('treats a cleared field as an error instead of sending 0', async () => {
    const fetchMock = vi.fn()
    vi.stubGlobal('fetch', fetchMock)
    render(<DiabetesDemo />)

    const glucose = screen.getByLabelText(/glucose/i)
    await userEvent.clear(glucose)

    expect(glucose).toHaveAttribute('aria-invalid', 'true')
    expect(screen.getByText('Required')).toBeInTheDocument()
    expect(submit()).toBeDisabled()
    await userEvent.click(submit())
    expect(fetchMock).not.toHaveBeenCalled()
  })

  it('shows the backend message when the model is unavailable (503)', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue(
        new Response(JSON.stringify({ detail: 'The diabetes research model is not available on this server.' }), {
          status: 503,
        }),
      ),
    )
    render(<DiabetesDemo />)
    await userEvent.click(submit())
    expect(await screen.findByRole('alert')).toHaveTextContent('not available on this server')
  })

  it('explains when the backend is unreachable', async () => {
    vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new TypeError('Failed to fetch')))
    render(<DiabetesDemo />)
    await userEvent.click(submit())
    expect(await screen.findByRole('alert')).toHaveTextContent('Backend unreachable')
  })
})

describe('ScoreBar', () => {
  it('shows the score as a number and a bar', () => {
    render(<ScoreBar score={0.73} label="score, not a probability" />)
    expect(screen.getByRole('meter')).toHaveAttribute('aria-valuenow', '0.73')
    expect(screen.getByText('0.73')).toBeInTheDocument()
  })

  it('keeps the bar inside its track for out-of-range scores', () => {
    const { rerender, container } = render(<ScoreBar score={1.4} label="x" />)
    const fill = () => container.querySelector<HTMLElement>('[data-score-fill]')!
    expect(screen.getByRole('meter')).toHaveAttribute('aria-valuenow', '1')
    expect(fill().style.width).toBe('100%')
    rerender(<ScoreBar score={-0.2} label="x" />)
    expect(fill().style.width).toBe('0%')
  })

})

describe('DiabetesDemo keyboard focus', () => {
  it('keeps keyboard focus on the button while running, then moves it to the result', async () => {
    let resolve!: (r: Response) => void
    const fetchMock = vi.fn(() => new Promise<Response>((r) => { resolve = r }))
    vi.stubGlobal('fetch', fetchMock)
    const { container } = render(<DiabetesDemo />)
    const button = container.querySelector<HTMLButtonElement>('button[type=submit]')!
    button.focus()
    await userEvent.keyboard('{Enter}')
    expect(button).toHaveFocus()
    expect(button).toHaveAttribute('aria-disabled', 'true')
    await userEvent.keyboard('{Enter}')
    expect(fetchMock).toHaveBeenCalledTimes(1)
    resolve(new Response(JSON.stringify(prediction)))
    expect(await screen.findByRole('heading', { level: 3 })).toHaveFocus()
  })
})
