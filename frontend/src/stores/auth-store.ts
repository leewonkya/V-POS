import { create } from 'zustand'

import type { AuthTokenResponse, AuthUser } from '@/features/auth/types'

const ACCESS_TOKEN_KEY = 'access_token'
const REFRESH_TOKEN_KEY = 'refresh_token'
const AUTH_USER_KEY = 'auth_user'

interface AuthState {
  initialized: boolean
  accessToken: string | null
  refreshToken: string | null
  user: AuthUser | null
  hydrateFromStorage: () => void
  setSession: (payload: AuthTokenResponse) => void
  setUser: (user: AuthUser | null) => void
  setInitialized: (value: boolean) => void
  clearSession: () => void
}

function readUserFromStorage() {
  const raw = localStorage.getItem(AUTH_USER_KEY)
  if (!raw) return null
  try {
    return JSON.parse(raw) as AuthUser
  } catch {
    return null
  }
}

export const useAuthStore = create<AuthState>((set) => ({
  initialized: false,
  accessToken: null,
  refreshToken: null,
  user: null,
  hydrateFromStorage: () => {
    set({
      accessToken: localStorage.getItem(ACCESS_TOKEN_KEY),
      refreshToken: localStorage.getItem(REFRESH_TOKEN_KEY),
      user: readUserFromStorage(),
    })
  },
  setSession: (payload) => {
    localStorage.setItem(ACCESS_TOKEN_KEY, payload.access_token)
    localStorage.setItem(REFRESH_TOKEN_KEY, payload.refresh_token)
    if (payload.user) {
      localStorage.setItem(AUTH_USER_KEY, JSON.stringify(payload.user))
    } else {
      localStorage.removeItem(AUTH_USER_KEY)
    }

    set({
      accessToken: payload.access_token,
      refreshToken: payload.refresh_token,
      user: payload.user,
    })
  },
  setUser: (user) => {
    if (user) {
      localStorage.setItem(AUTH_USER_KEY, JSON.stringify(user))
    } else {
      localStorage.removeItem(AUTH_USER_KEY)
    }
    set({ user })
  },
  setInitialized: (value) => set({ initialized: value }),
  clearSession: () => {
    localStorage.removeItem(ACCESS_TOKEN_KEY)
    localStorage.removeItem(REFRESH_TOKEN_KEY)
    localStorage.removeItem(AUTH_USER_KEY)
    set({
      accessToken: null,
      refreshToken: null,
      user: null,
      initialized: true,
    })
  },
}))

