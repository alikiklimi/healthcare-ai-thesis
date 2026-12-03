import { useEffect, useState } from 'react'

/**
 * Minimal hash router: `#/diabetes` → '/diabetes'. Hash URLs work on GitHub Pages (no server
 * rewrites) and keep each page linkable. Other hashes (none are used) are treated as the home page.
 */
export const ROUTES = ['/', '/diabetes', '/dermatology', '/analytics', '/about'] as const
export type Route = (typeof ROUTES)[number]

export function parseHash(hash: string): Route | null {
  const path = hash.startsWith('#/') ? hash.slice(1).replace(/\/+$/, '') || '/' : '/'
  return (ROUTES as readonly string[]).includes(path) ? (path as Route) : null
}

export const href = (route: Route) => `#${route}`

/** The current route, or null for an unknown address (the not-found page). */
export function useRoute(): Route | null {
  const [route, setRoute] = useState(() => parseHash(window.location.hash))
  useEffect(() => {
    const onChange = () => setRoute(parseHash(window.location.hash))
    window.addEventListener('hashchange', onChange)
    return () => window.removeEventListener('hashchange', onChange)
  }, [])
  return route
}
