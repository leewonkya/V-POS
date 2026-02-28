import { useEffect, useRef, type PropsWithChildren } from 'react'

import { getMe } from '@/features/auth/api/auth-api'
import { useAuthStore } from '@/stores/auth-store'

export function AuthBootstrap({ children }: PropsWithChildren) {
  const hydrateFromStorage = useAuthStore((state) => state.hydrateFromStorage)
  const setUser = useAuthStore((state) => state.setUser)
  const clearSession = useAuthStore((state) => state.clearSession)
  const setInitialized = useAuthStore((state) => state.setInitialized)

  const didRun = useRef(false)

  useEffect(() => {
    if (didRun.current) return
    didRun.current = true

    async function bootstrap() {
      hydrateFromStorage()

      const token = localStorage.getItem('access_token')
      if (!token) {
        setInitialized(true)
        return
      }

      try {
        const me = await getMe()
        setUser(me)
      } catch {
        clearSession()
        return
      }

      setInitialized(true)
    }

    void bootstrap()
  }, [clearSession, hydrateFromStorage, setInitialized, setUser])

  return children
}

