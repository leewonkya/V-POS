export type CustomerGroup = 'REGULAR' | 'VIP' | 'WHOLESALE'

export interface Customer {
  id: string
  name: string
  phone: string
  email: string | null
  address?: string | null
  customer_group: CustomerGroup
  loyalty_points: number
  total_spent: string
  notes?: string | null
  is_guest: boolean
  created_at: string
  updated_at?: string
}

export interface CustomerCreatePayload {
  name: string
  phone: string
  email?: string
  address?: string
  customer_group: CustomerGroup
  notes?: string
}

export interface CustomerUpdatePayload {
  name?: string
  phone?: string
  email?: string
  address?: string
  customer_group?: CustomerGroup
  notes?: string
}

export interface CustomerListQuery {
  page?: number
  page_size?: number
  search?: string
  customer_group?: CustomerGroup
}

