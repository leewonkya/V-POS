import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import { apiClient } from '@/api/client'
import type { ApiResponse } from '@/api/types'
import type {
  Category,
  CategoryCreatePayload,
  CategoryUpdatePayload,
  FlatCategory,
} from '@/features/categories/types'

const categoryKeys = {
  all: ['categories'] as const,
}

export function flattenCategories(
  categories: Category[],
  depth = 0,
  bucket: FlatCategory[] = [],
): FlatCategory[] {
  categories.forEach((category) => {
    bucket.push({ ...category, depth })
    if (category.children.length > 0) {
      flattenCategories(category.children, depth + 1, bucket)
    }
  })
  return bucket
}

async function fetchCategories(): Promise<Category[]> {
  const response = await apiClient.get<ApiResponse<Category[]>>('/categories')
  return response.data.data
}

async function createCategory(payload: CategoryCreatePayload): Promise<Category> {
  const response = await apiClient.post<ApiResponse<Category>>('/categories', payload)
  return response.data.data
}

async function updateCategory({
  id,
  payload,
}: {
  id: string
  payload: CategoryUpdatePayload
}): Promise<Category> {
  const response = await apiClient.patch<ApiResponse<Category>>(`/categories/${id}`, payload)
  return response.data.data
}

async function deleteCategory(id: string): Promise<void> {
  await apiClient.delete(`/categories/${id}`)
}

export function useCategories() {
  return useQuery({
    queryKey: categoryKeys.all,
    queryFn: fetchCategories,
  })
}

export function useCreateCategory() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: createCategory,
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: categoryKeys.all })
      await queryClient.invalidateQueries({ queryKey: ['products'] })
    },
  })
}

export function useUpdateCategory() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: updateCategory,
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: categoryKeys.all })
      await queryClient.invalidateQueries({ queryKey: ['products'] })
    },
  })
}

export function useDeleteCategory() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: deleteCategory,
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: categoryKeys.all })
      await queryClient.invalidateQueries({ queryKey: ['products'] })
    },
  })
}

