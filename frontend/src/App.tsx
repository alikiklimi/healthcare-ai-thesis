import { lazy, Suspense, useEffect, useRef, type MouseEvent } from 'react'
import { LanguageSwitch } from './components/LanguageSwitch'
import { MainNav } from './components/MainNav'
import { StatusPill } from './components/StatusPill'
import { useBackendInfo } from './hooks/useBackendInfo'
import { useI18n } from './i18n/core'
import { I18nProvider } from './i18n/I18nProvider'
import { m } from 'motion/react'
import { Logo } from './components/Logo'
import { Notice } from './components/Notice'
import { MotionRoot } from './motion/MotionRoot'
import { ThemeProvider } from './theme/ThemeProvider'
import { ThemeToggle } from './components/ThemeToggle'
import { href, useRoute, type Route } from './lib/router'
import { HomePage } from './pages/HomePage'
import { DermatologyPage, NotFoundPage } from './pages/Pages'

// The pages that carry the committed result and analytics records load on demand.
const DiabetesPage = lazy(() => import('./pages/DiabetesPage').then((mod) => ({ default: mod.DiabetesPage })))
const AnalyticsRoute = lazy(() => import('./pages/AnalyticsRoute').then((mod) => ({ default: mod.AnalyticsRoute })))
const AboutPage = lazy(() => import('./pages/AboutPage').then((mod) => ({ default: mod.AboutPage })))

const TITLE_KEY = {
  '/': null,
  '/diabetes': 'diabetes',
  '/dermatology': 'dermatology',
  '/analytics': 'analytics',
  '/about': 'about',
} as const satisfies Record<Route, string | null>

function Shell() {
  const backend = useBackendInfo()
  const route = useRoute()
  const { t } = useI18n()

  // Tab title follows the page and the language.
  const titleKey = route === null ? null : TITLE_KEY[route]
  const pageName = route === null ? t.pages.notFoundTitle : titleKey ? t.nav[titleKey] : null
  useEffect(() => {
    document.title = pageName ? t.pages.docTitle(pageName) : 'Αλικάντζαρος'
  }, [pageName, t])

  // After moving to another page (not on first load), start at the top and put focus on the new
  // page's heading so keyboard and screen-reader users land on the new content.
  // Compare with the previous route rather than a "first run" flag: StrictMode runs effects twice.
  const shown = useRef(route)
  useEffect(() => {
    if (shown.current === route) return
    shown.current = route
    window.scrollTo(0, 0)
    const focusTitle = () => {
      const title = document.getElementById('page-title')
      title?.focus()
      return title !== null
    }
    if (focusTitle()) return
    // A page loaded on demand is not there yet: focus its heading as soon as it appears.
    const main = document.getElementById('main')
    if (!main) return
    const watcher = new MutationObserver(() => {
      if (focusTitle()) watcher.disconnect()
    })
    watcher.observe(main, { childList: true, subtree: true })
    return () => watcher.disconnect()
  }, [route])

  // The skip link must not change the hash: the hash is the page address.
  const skipToMain = (e: MouseEvent<HTMLAnchorElement>) => {
    e.preventDefault()
    document.getElementById('main')?.focus()
  }

  return (
    <div className="flex min-h-dvh flex-col bg-canvas text-ink">
      <a
        href="#main"
        onClick={skipToMain}
        className="sr-only rounded-lg bg-surface px-4 py-2 text-sm font-medium text-ink shadow focus:not-sr-only focus:fixed focus:top-3 focus:left-3 focus:z-50 focus:outline-2 focus:outline-accent"
      >
        {t.skipLink}
      </a>
      <header className="border-b border-line bg-canvas/80 backdrop-blur">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center gap-x-5 gap-y-3 px-4 py-4 sm:px-6">
          <a href={href('/')} className="flex items-center gap-2">
            <Logo />
            <span className="chunky text-xl lowercase">Αλικάντζαρος</span>
          </a>
          <div className="order-last w-full md:order-none md:w-auto">
            <MainNav current={route} />
          </div>
          <div className="ml-auto flex items-center gap-3">
            <LanguageSwitch />
            <ThemeToggle />
          </div>
        </div>
      </header>

      <main id="main" tabIndex={-1} className="mx-auto w-full max-w-6xl flex-1 px-4 py-10 focus:outline-none sm:px-6 sm:py-14">
        {/* The home page places the notice itself, after the key numbers. */}
        {route !== '/' && <Notice className="mb-10" />}
        {/* A quick entrance for each page; focus still moves to the new h1 (effect above). */}
        <m.div key={route ?? 'not-found'} initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.25, ease: 'easeOut' }}>
          {/* Fallback keeps the space so the footer does not jump while a page loads. */}
          <Suspense fallback={<div className="min-h-[60vh]" />}>
            {route === '/' && <HomePage backend={backend} />}
            {route === '/diabetes' && <DiabetesPage />}
            {route === '/dermatology' && <DermatologyPage />}
            {route === '/analytics' && <AnalyticsRoute />}
            {route === '/about' && <AboutPage />}
            {route === null && <NotFoundPage />}
          </Suspense>
        </m.div>
      </main>

      <footer className="border-t border-line">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-3 px-4 py-6 text-xs text-muted sm:px-6">
          <span>{t.footer}</span>
          <StatusPill state={backend} />
        </div>
      </footer>
    </div>
  )
}

export default function App() {
  return (
    <I18nProvider>
      <ThemeProvider>
        <MotionRoot>
          <Shell />
        </MotionRoot>
      </ThemeProvider>
    </I18nProvider>
  )
}
