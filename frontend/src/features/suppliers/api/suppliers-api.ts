import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import { apiClient } from '@/api/client'
import type { ApiResponse, PaginatedApiResponse } from '@/api/types'
import type {
  Supplier,
  SupplierCreatePayload,
  SupplierListQuery,
  SupplierUpdatePayload,
} from '@/features/suppliers/types'

const supplierKeys = {
  all: ['suppliers'] as const,
  list: (query: SupplierListQuery) => [...supplierKeys.all, query] as const,
}

async function fetchSuppliers(query: SupplierListQuery): Promise<PaginatedApiResponse<Supplier>> {
  const response = await apiClient.get<PaginatedApiResponse<Supplier>>('/suppliers', { params: query })
  return response.data
}

async function createSupplier(payload: SupplierCreatePayload): Promise<Supplier> {
  const response = await apiClient.post<ApiResponse<Supplier>>('/suppliers', payload)
  return response.data.data
}

async function updateSupplier({
  id,
  payload,
}: {
  id: string
  payload: SupplierUpdatePayload
}): Promise<Supplier> {
  const response = await apiClient.patch<ApiResponse<Supplier>>(`/suppliers/${id}`, payload)
  return response.data.data
}

async function deleteSupplier(id: string): Promise<void> {
  await apiClient.delete(`/suppliers/${id}`)
}

export function useSuppliers(query: SupplierListQuery) {
  return useQuery({
    queryKey: supplierKeys.list(query),
    queryFn: () => fetchSuppliers(query),
  })
}

export function useCreateSupplier() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: createSupplier,
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: supplierKeys.all })
    },
  })
}

export function useUpdateSupplier() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: updateSupplier,
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: supplierKeys.all })
    },
  })
}

export function useDeleteSupplier() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: deleteSupplier,
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: supplierKeys.all })
    },
  })
}

