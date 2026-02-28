export interface Category {
  id: string
  name: string
  description: string | null
  parent_id: string | null
  children: Category[]
  created_at: string
}

export interface FlatCategory extends Category {
  depth: number
}

export interface CategoryCreatePayload {
  name: string
  description?: string
  parent_id?: string
}

export interface CategoryUpdatePayload {
  name?: string
  description?: string
  parent_id?: string | null
}

