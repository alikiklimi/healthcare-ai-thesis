import { createContext, useContext } from 'react'
import { safeStorage } from '../i18n/core'

export type Theme = 'light' | 'dark'
export const THEME_KEY = 'theme'
export const DARK_QUERY = '(prefers-color-scheme: dark)'

/** Saved choice first, otherwise the system setting. (index.html runs the same rule before first paint.) */
export function detectTheme(saved: string | null, prefersDark: boolean): Theme {
  if (saved === 'dark' || saved === 'light') return saved
  return prefersDark ? 'dark' : 'light'
}

export function initialTheme(): Theme {
  const prefersDark = typeof window !== 'undefined' && !!window.matchMedia?.(DARK_QUERY).matches
  return detectTheme(safeStorage()?.getItem(THEME_KEY) ?? null, prefersDark)
}

export interface ThemeState {
  theme: Theme
  setTheme: (theme: Theme) => void
  toggle: () => void
}

export const ThemeContext = createContext<ThemeState>({ theme: 'light', setTheme: () => {}, toggle: () => {} })

export const useTheme = () => useContext(ThemeContext)
