import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it } from 'vitest'
import { I18nProvider } from '../i18n/I18nProvider'
import { Disclosure } from './Disclosure'
import { LanguageSwitch } from './LanguageSwitch'

function setup() {
  render(
    <I18nProvider initial="en">
      <LanguageSwitch />
      <Disclosure label="Test results" id="test-details">
        <p>Inside text</p>
      </Disclosure>
    </I18nProvider>,
  )
}

describe('Disclosure', () => {
  it('starts closed and says what it holds', () => {
    setup()
    expect(screen.getByRole('button', { name: 'Show details: Test results' })).toHaveAttribute('aria-expanded', 'false')
    expect(screen.queryByRole('region', { name: 'Test results' })).not.toBeInTheDocument()
  })

  it('opens with Enter and closes with Space', async () => {
    setup()
    screen.getByRole('button', { name: 'Show details: Test results' }).focus()
    await userEvent.keyboard('{Enter}')
    const button = screen.getByRole('button', { name: 'Hide details: Test results' })
    expect(button).toHaveAttribute('aria-expanded', 'true')
    expect(screen.getByRole('region', { name: 'Test results' })).toHaveTextContent('Inside text')
    await userEvent.keyboard(' ')
    expect(screen.getByRole('button', { name: 'Show details: Test results' })).toHaveAttribute('aria-expanded', 'false')
  })

  it('stays open when the language changes', async () => {
    setup()
    await userEvent.click(screen.getByRole('button', { name: 'Show details: Test results' }))
    await userEvent.click(screen.getByRole('button', { name: /Ελληνικά/ }))
    expect(screen.getByRole('button', { name: 'Λιγότερα: Test results' })).toHaveAttribute('aria-expanded', 'true')
  })

  it('always has the element its button controls', async () => {
    setup()
    const region = () => document.getElementById('test-details')!
    expect(region()).toHaveAttribute('hidden')
    await userEvent.click(screen.getByRole('button', { name: 'Show details: Test results' }))
    expect(region()).not.toHaveAttribute('hidden')
    expect(region()).toHaveTextContent('Inside text')
  })
})
