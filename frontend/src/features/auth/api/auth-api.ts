import { useMutation } from '@tanstack/react-query'

import { apiClient } from '@/api/client'
import type { ApiResponse } from '@/api/types'
import type { AuthTokenResponse, AuthUser, LoginPayload } from '@/features/auth/types'

interface RefreshPayload {
  refresh_token: string
}

export async function login(payload: LoginPayload): Promise<AuthTokenResponse> {
  const response = await apiClient.post<ApiResponse<AuthTokenResponse>>('/auth/login', payload)
  return response.data.data
}

export async function getMe(): Promise<AuthUser> {
  const response = await apiClient.get<ApiResponse<AuthUser>>('/auth/me')
  return response.data.data
}

export async function refreshToken(payload: RefreshPayload): Promise<AuthTokenResponse> {
  const response = await apiClient.post<ApiResponse<AuthTokenResponse>>('/auth/refresh', payload)
  return response.data.data
}

export async function logout(payload: RefreshPayload): Promise<void> {
  await apiClient.post('/auth/logout', payload)
}

export function useLogin() {
  return useMutation({
    mutationFn: login,
  })
}

export function useLogout() {
  return useMutation({
    mutationFn: logout,
  })
}

