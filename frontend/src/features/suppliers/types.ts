export interface Supplier {
  id: string
  name: string
  contact_person: string | null
  phone: string
  email: string | null
  tax_code: string | null
  is_active: boolean
  product_count: number
  created_at: string
}

export interface SupplierCreatePayload {
  name: string
  contact_person?: string
  phone: string
  email?: string
  tax_code?: string
  is_active: boolean
}

export interface SupplierUpdatePayload {
  name?: string
  contact_person?: string
  phone?: string
  email?: string
  tax_code?: string | null
  is_active?: boolean
}

export interface SupplierListQuery {
  page?: number
  page_size?: number
  search?: string
  is_active?: boolean
}

