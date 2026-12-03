import '@testing-library/jest-dom/vitest'
import { cleanup } from '@testing-library/react'
import { afterEach, vi } from 'vitest'

// jsdom has no matchMedia (theme and reduced-motion queries); default: nothing matches.
if (!window.matchMedia) {
  window.matchMedia = (query: string) =>
    ({ matches: false, media: query, onchange: null, addEventListener: () => {}, removeEventListener: () => {},
       addListener: () => {}, removeListener: () => {}, dispatchEvent: () => false }) as MediaQueryList
}

// jsdom has no IntersectionObserver (scroll-in animations); report every element as visible at once.
class VisibleObserver {
  private callback: IntersectionObserverCallback
  constructor(callback: IntersectionObserverCallback) {
    this.callback = callback
  }
  observe(target: Element) {
    this.callback([{ isIntersecting: true, target, intersectionRatio: 1 } as IntersectionObserverEntry], this as never)
  }
  unobserve() {}
  disconnect() {}
  takeRecords() { return [] }
}
if (typeof window.IntersectionObserver === 'undefined') {
  window.IntersectionObserver = VisibleObserver as unknown as typeof IntersectionObserver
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
