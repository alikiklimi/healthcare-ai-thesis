import '@testing-library/jest-dom/vitest'
import { cleanup } from '@testing-library/react'
import { afterEach } from 'vitest'

// jsdom has no layout; page changes call scrollTo.
window.scrollTo = () => {}

afterEach(() => {
  cleanup()
  localStorage.clear() // the saved language must not leak between tests
  document.documentElement.lang = 'en'
  window.location.hash = '' // each test starts on the home page
})
