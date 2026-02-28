import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import { apiClient } from '@/api/client'
import type { ApiResponse, PaginatedApiResponse } from '@/api/types'
import type {
  Customer,
  CustomerCreatePayload,
  CustomerListQuery,
  CustomerUpdatePayload,
} from '@/features/customers/types'

const customerKeys = {
  all: ['customers'] as const,
  list: (query: CustomerListQuery) => [...customerKeys.all, query] as const,
}

async function fetchCustomers(query: CustomerListQuery): Promise<PaginatedApiResponse<Customer>> {
  const response = await apiClient.get<PaginatedApiResponse<Customer>>('/customers', { params: query })
  return response.data
}

async function createCustomer(payload: CustomerCreatePayload): Promise<Customer> {
  const response = await apiClient.post<ApiResponse<Customer>>('/customers', payload)
  return response.data.data
}

async function updateCustomer({
  id,
  payload,
}: {
  id: string
  payload: CustomerUpdatePayload
}): Promise<Customer> {
  const response = await apiClient.patch<ApiResponse<Customer>>(`/customers/${id}`, payload)
  return response.data.data
}

async function deleteCustomer(id: string): Promise<void> {
  await apiClient.delete(`/customers/${id}`)
}

export function useCustomers(query: CustomerListQuery) {
  return useQuery({
    queryKey: customerKeys.list(query),
    queryFn: () => fetchCustomers(query),
  })
}

export function useCreateCustomer() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: createCustomer,
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: customerKeys.all })
    },
  })
}

export function useUpdateCustomer() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: updateCustomer,
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: customerKeys.all })
    },
  })
}

export function useDeleteCustomer() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: deleteCustomer,
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: customerKeys.all })
    },
  })
}

