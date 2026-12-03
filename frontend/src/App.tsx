import { useEffect, useRef, type MouseEvent } from 'react'
import { LanguageSwitch } from './components/LanguageSwitch'
import { MainNav } from './components/MainNav'
import { StatusPill } from './components/StatusPill'
import { useBackendInfo } from './hooks/useBackendInfo'
import { useI18n } from './i18n/core'
import { I18nProvider } from './i18n/I18nProvider'
import { MotionRoot } from './motion/MotionRoot'
import { ThemeProvider } from './theme/ThemeProvider'
import { ThemeToggle } from './components/ThemeToggle'
import { href, useRoute, type Route } from './lib/router'
import { AboutPage } from './pages/AboutPage'
import { HomePage } from './pages/HomePage'
import { AnalyticsRoute, DermatologyPage, DiabetesPage, NotFoundPage } from './pages/Pages'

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
    document.getElementById('page-title')?.focus()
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
      <header className="border-b border-line">
        <div className="mx-auto flex max-w-5xl flex-wrap items-center justify-between gap-x-4 gap-y-3 px-4 py-4 sm:px-6">
          <a href={href('/')} className="font-display text-lg font-semibold tracking-tight">
            Αλικάντζαρος
          </a>
          <div className="flex items-center gap-3">
            <StatusPill state={backend} />
            <LanguageSwitch />
            <ThemeToggle />
          </div>
          <div className="w-full">
            <MainNav current={route} />
          </div>
        </div>
      </header>

      <main id="main" tabIndex={-1} className="mx-auto w-full max-w-5xl flex-1 px-4 py-12 focus:outline-none sm:px-6 sm:py-16">
        <aside
          aria-label={t.disclaimerLabel}
          className="mb-10 max-w-2xl rounded-xl border border-warn-line bg-warn-bg px-4 py-3 text-sm text-warn-ink"
        >
          <strong className="font-semibold">{t.disclaimerLead}</strong> {t.disclaimer}
        </aside>
        {route === '/' && <HomePage backend={backend} />}
        {route === '/diabetes' && <DiabetesPage />}
        {route === '/dermatology' && <DermatologyPage />}
        {route === '/analytics' && <AnalyticsRoute />}
        {route === '/about' && <AboutPage />}
        {route === null && <NotFoundPage />}
      </main>

      <footer className="border-t border-line">
        <div className="mx-auto max-w-5xl px-4 py-6 text-xs text-muted sm:px-6">{t.footer}</div>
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
