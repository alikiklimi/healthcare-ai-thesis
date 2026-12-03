import '@testing-library/jest-dom/vitest'
import { cleanup } from '@testing-library/react'
import { afterEach, vi } from 'vitest'

// jsdom has no matchMedia (theme and reduced-motion queries); default: nothing matches.
if (!window.matchMedia) {
  window.matchMedia = (query: string) =>
    ({ matches: false, media: query, onchange: null, addEventListener: () => {}, removeEventListener: () => {},
       addListener: () => {}, removeListener: () => {}, dispatchEvent: () => false }) as MediaQueryList
}

// jsdom has no layout; page changes call scrollTo.
window.scrollTo = () => {}

afterEach(() => {
  cleanup()
  localStorage.clear() // the saved language must not leak between tests
  document.documentElement.lang = 'en'
  window.location.hash = '' // each test starts on the home page
  delete document.documentElement.dataset.theme
  vi.restoreAllMocks()
})
