import { type ReactNode, useCallback, useEffect, useMemo, useState } from 'react'
import { safeStorage } from '../i18n/core'
import { DARK_QUERY, initialTheme, type Theme, ThemeContext, THEME_KEY } from './core'

export function ThemeProvider({ children }: { children: ReactNode }) {
  const [theme, setThemeState] = useState<Theme>(initialTheme)

  const setTheme = useCallback((next: Theme) => {
    setThemeState(next)
    safeStorage()?.setItem(THEME_KEY, next)
  }, [])

  // Follow later system changes only while the visitor has not chosen a theme.
  useEffect(() => {
    const query = window.matchMedia?.(DARK_QUERY)
    if (!query) return
    const onChange = (e: MediaQueryListEvent) => {
      if (!safeStorage()?.getItem(THEME_KEY)) setThemeState(e.matches ? 'dark' : 'light')
    }
    query.addEventListener('change', onChange)
    return () => query.removeEventListener('change', onChange)
  }, [])

  useEffect(() => {
    document.documentElement.dataset.theme = theme
  }, [theme])

  const value = useMemo(
    () => ({ theme, setTheme, toggle: () => setTheme(theme === 'dark' ? 'light' : 'dark') }),
    [theme, setTheme],
  )
  return <ThemeContext.Provider value={value}>{children}</ThemeContext.Provider>
}
