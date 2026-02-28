import { Navigate, Outlet, useLocation } from 'react-router-dom'

import { useAuthStore } from '@/stores/auth-store'

export function RequireAuth() {
  const initialized = useAuthStore((state) => state.initialized)
  const accessToken = useAuthStore((state) => state.accessToken)
  const location = useLocation()

  if (!initialized) {
    return (
      <div className="min-h-screen bg-navy-50 p-4">
        <div className="surface-card mx-auto mt-10 max-w-xl p-6 text-sm text-navy-600">
          Checking session...
        </div>
      </div>
    )
  }

  if (!accessToken) {
    const redirect = `${location.pathname}${location.search}`
    return <Navigate to={`/login?redirect=${encodeURIComponent(redirect)}`} replace />
  }

  return <Outlet />
}

