export interface ApiResponse<TData> {
  data: TData
  message: string
  status_code: number
}

export interface PaginationMeta {
  page: number
  page_size: number
  total: number
  total_pages: number
}

export interface PaginatedApiResponse<TData> {
  data: TData[]
  pagination: PaginationMeta
}

