export type ProductUnit = 'PCS' | 'KG' | 'BOX' | 'LITER' | 'METER' | 'PACK' | 'DOZEN' | 'SET'

export interface ProductCategorySummary {
  id: string
  name: string
  parent_id: string | null
}

export interface Product {
  id: string
  name: string
  sku: string
  barcode: string | null
  description: string | null
  category_id: string | null
  category: ProductCategorySummary | null
  cost_price: string
  selling_price: string
  image_url: string | null
  unit: ProductUnit
  is_active: boolean
  created_at: string
  updated_at: string
}

export interface ProductCreatePayload {
  name: string
  sku?: string
  barcode?: string
  description?: string
  category_id?: string
  cost_price: number
  selling_price: number
  image_url?: string
  unit: ProductUnit
  is_active: boolean
}

export interface ProductUpdatePayload {
  name?: string
  barcode?: string
  description?: string
  category_id?: string | null
  cost_price?: number
  selling_price?: number
  image_url?: string
  unit?: ProductUnit
  is_active?: boolean
}

export interface ProductListQuery {
  page?: number
  page_size?: number
  search?: string
  category_id?: string
  is_active?: boolean
}

