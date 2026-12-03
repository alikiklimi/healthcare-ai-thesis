import { act, render, screen } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { formatters } from '../i18n/core'
import { CountUp } from './CountUp'
import { Highlight } from './Highlight'
import { MotionRoot } from './MotionRoot'
import { Reveal } from './Reveal'

function reduceMotion(on: boolean) {
  vi.spyOn(window, 'matchMedia').mockImplementation((q: string) => ({
    matches: on && q.includes('reduce'), media: q, onchange: null,
    addEventListener: () => {}, removeEventListener: () => {}, addListener: () => {}, removeListener: () => {}, dispatchEvent: () => false,
  }) as MediaQueryList)
}

const el = formatters('el')

afterEach(() => vi.useRealTimers())

describe('CountUp', () => {
  it('always gives screen readers the final, localised value', () => {
    render(<MotionRoot><CountUp value={10015} format={el.int} /></MotionRoot>)
    expect(document.querySelector('.sr-only')).toHaveTextContent('10.015')
  })

  it('shows the final value at once when motion is reduced', () => {
    reduceMotion(true)
    render(<MotionRoot><CountUp value={10015} format={el.int} /></MotionRoot>)
    expect(document.querySelector('[aria-hidden="true"]')).toHaveTextContent('10.015')
  })
})

describe('Reveal', () => {
  it('renders plainly visible content when motion is reduced', () => {
    reduceMotion(true)
    render(<MotionRoot><Reveal><p>hello</p></Reveal></MotionRoot>)
    expect(screen.getByText('hello').parentElement?.style.opacity ?? '').not.toBe('0')
  })

  it('never leaves content invisible, even if it is never reported in view', () => {
    vi.useFakeTimers()
    // An observer that never reports anything (old browser, print, unusual layout).
    vi.stubGlobal('IntersectionObserver', class { observe() {} unobserve() {} disconnect() {} takeRecords() { return [] } })
    render(<MotionRoot><Reveal><p>hello</p></Reveal></MotionRoot>)
    act(() => { vi.advanceTimersByTime(1600) })
    expect(screen.getByText('hello').parentElement).toHaveAttribute('data-revealed', 'true')
    vi.unstubAllGlobals()
  })
})

describe('Highlight', () => {
  it('waits to wipe in until the word is in view', () => {
    vi.stubGlobal('IntersectionObserver', class { observe() {} unobserve() {} disconnect() {} takeRecords() { return [] } })
    const { container } = render(<Highlight color="yellow">read</Highlight>)
    expect(container.querySelector('[data-highlight-block]')).not.toHaveAttribute('data-started')
  })

  it('starts the wipe once the word is in view', () => {
    const { container } = render(<Highlight color="yellow">read</Highlight>)
    expect(container.querySelector('[data-highlight-block]')).toHaveAttribute('data-started')
  })

  it('sets the word in the chunky style on a topic colour', () => {
    render(<MotionRoot><p>Can AI <Highlight color="yellow">read</Highlight> health data?</p></MotionRoot>)
    const word = screen.getByText('read')
    expect(word.closest('.chunky')).not.toBeNull()
    expect(screen.getByText(/Can AI/)).toHaveTextContent('Can AI read health data?')
  })
})
