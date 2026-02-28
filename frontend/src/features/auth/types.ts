export interface AuthPermission {
  id: string
  name: string
  feature: string
  action: string
}

export interface AuthRole {
  id: string
  name: string
  permissions: AuthPermission[]
}

export interface AuthUser {
  id: string
  email: string
  username: string
  full_name: string
  is_active: boolean
  role: AuthRole | null
  last_login: string | null
  created_at: string
}

export interface LoginPayload {
  username: string
  password: string
}

export interface AuthTokenResponse {
  access_token: string
  refresh_token: string
  token_type: string
  user: AuthUser | null
}

