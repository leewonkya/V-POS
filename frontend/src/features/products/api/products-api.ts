import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import { apiClient } from '@/api/client'
import type { ApiResponse, PaginatedApiResponse } from '@/api/types'
import type {
  Product,
  ProductCreatePayload,
  ProductListQuery,
  ProductUpdatePayload,
} from '@/features/products/types'

const productKeys = {
  all: ['products'] as const,
  list: (query: ProductListQuery) => [...productKeys.all, query] as const,
}

async function fetchProducts(query: ProductListQuery): Promise<PaginatedApiResponse<Product>> {
  const response = await apiClient.get<PaginatedApiResponse<Product>>('/products', { params: query })
  return response.data
}

async function createProduct(payload: ProductCreatePayload): Promise<Product> {
  const response = await apiClient.post<ApiResponse<Product>>('/products', payload)
  return response.data.data
}

async function updateProduct({
  id,
  payload,
}: {
  id: string
  payload: ProductUpdatePayload
}): Promise<Product> {
  const response = await apiClient.patch<ApiResponse<Product>>(`/products/${id}`, payload)
  return response.data.data
}

async function deleteProduct(id: string): Promise<void> {
  await apiClient.delete(`/products/${id}`)
}

export function useProducts(query: ProductListQuery) {
  return useQuery({
    queryKey: productKeys.list(query),
    queryFn: () => fetchProducts(query),
  })
}

export function useCreateProduct() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: createProduct,
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: productKeys.all })
    },
  })
}

export function useUpdateProduct() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: updateProduct,
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: productKeys.all })
    },
  })
}

export function useDeleteProduct() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: deleteProduct,
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: productKeys.all })
    },
  })
}

