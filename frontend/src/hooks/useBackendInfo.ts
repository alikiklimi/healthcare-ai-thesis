import { useEffect, useState } from 'react'
import { api } from '../lib/api'
import type { ApiInfo } from '../lib/types'

export type BackendState =
  | { status: 'loading' }
  | { status: 'online'; info: ApiInfo }
  | { status: 'offline'; error: string }

export function useBackendInfo(): BackendState {
  const [state, setState] = useState<BackendState>({ status: 'loading' })

  useEffect(() => {
    const controller = new AbortController()
    api
      .info(controller.signal)
      .then((info) => setState({ status: 'online', info }))
      .catch((err: unknown) => {
        if (controller.signal.aborted) return
        setState({ status: 'offline', error: err instanceof Error ? err.message : 'Unknown error' })
      })
    return () => controller.abort()
  }, [])

  return state
}
