import { type ReactNode, useCallback, useEffect, useMemo, useState } from 'react'
import { detectLang, I18nContext, type Lang, make, safeStorage, STORAGE_KEY } from './core'

export function I18nProvider({ children, initial }: { children: ReactNode; initial?: Lang }) {
  const [lang, setLangState] = useState<Lang>(() => initial ?? detectLang())
  const setLang = useCallback((next: Lang) => {
    setLangState(next)
    safeStorage()?.setItem(STORAGE_KEY, next)
  }, [])
  useEffect(() => {
    document.documentElement.lang = lang
  }, [lang])
  const value = useMemo(() => make(lang, setLang), [lang, setLang])
  return <I18nContext.Provider value={value}>{children}</I18nContext.Provider>
}
