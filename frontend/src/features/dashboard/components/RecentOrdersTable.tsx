import {
  ArrowUpDown,
  ChevronLeft,
  ChevronRight,
  Clock3,
  Search,
  X,
} from 'lucide-react'
import { useMemo, useState } from 'react'

import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader } from '@/components/ui/card'
import type { OrderStatus, RecentOrder } from '@/features/dashboard/types'
import { formatCurrencyVND } from '@/lib/utils'

interface RecentOrdersTableProps {
  items: RecentOrder[]
}

type SortKey = 'receiptNumber' | 'total' | 'createdAt'
type SortDirection = 'asc' | 'desc'

function statusToVariant(status: OrderStatus): 'success' | 'warning' | 'danger' {
  switch (status) {
    case 'PAID':
      return 'success'
    case 'PENDING':
      return 'warning'
    case 'REFUNDED':
      return 'danger'
    default:
      return 'warning'
  }
}

export function RecentOrdersTable({ items }: RecentOrdersTableProps) {
  const [query, setQuery] = useState('')
  const [sortBy, setSortBy] = useState<SortKey>('createdAt')
  const [sortDirection, setSortDirection] = useState<SortDirection>('desc')
  const [page, setPage] = useState(1)
  const [pageSize, setPageSize] = useState(5)

  const filteredOrders = useMemo(() => {
    const normalized = query.trim().toLowerCase()
    if (!normalized) return items
    return items.filter((item) => {
      return (
        item.receiptNumber.toLowerCase().includes(normalized) ||
        item.customer.toLowerCase().includes(normalized)
      )
    })
  }, [items, query])

  const sortedOrders = useMemo(() => {
    return [...filteredOrders].sort((a, b) => {
      const directionFactor = sortDirection === 'asc' ? 1 : -1
      if (sortBy === 'total') return (a.total - b.total) * directionFactor
      if (sortBy === 'receiptNumber') return a.receiptNumber.localeCompare(b.receiptNumber) * directionFactor
      return (
        (new Date(a.createdAt).getTime() - new Date(b.createdAt).getTime()) * directionFactor
      )
    })
  }, [filteredOrders, sortBy, sortDirection])

  const total = sortedOrders.length
  const totalPages = Math.max(1, Math.ceil(total / pageSize))
  const safePage = Math.min(page, totalPages)
  const startIndex = (safePage - 1) * pageSize
  const endIndex = Math.min(startIndex + pageSize, total)
  const pageItems = sortedOrders.slice(startIndex, endIndex)

  function handleSort(key: SortKey) {
    if (sortBy === key) {
      setSortDirection((prev) => (prev === 'asc' ? 'desc' : 'asc'))
      return
    }
    setSortBy(key)
    setSortDirection('desc')
  }

  return (
    <Card className="animate-fade-up stagger-3 min-w-0">
      <CardHeader className="pb-2">
        <div className="flex flex-col gap-3 md:flex-row md:items-center md:justify-between">
          <div>
            <h2 className="font-sans text-lg font-bold text-navy-900">Recent Orders</h2>
            <p className="text-xs text-navy-600">Fast view of latest transactions</p>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <div className="relative">
              <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-navy-500" />
              <input
                value={query}
                onChange={(event) => {
                  setQuery(event.target.value)
                  setPage(1)
                }}
                placeholder="Search order or customer"
                className="h-11 w-64 rounded-md border border-navy-300 bg-white py-2 pl-9 pr-9 text-sm text-navy-900 outline-none transition focus:border-primary-500 focus:ring-2 focus:ring-primary-500/20"
              />
              {query ? (
                <button
                  type="button"
                  aria-label="Clear search"
                  onClick={() => {
                    setQuery('')
                    setPage(1)
                  }}
                  className="absolute right-2 top-1/2 flex h-7 w-7 -translate-y-1/2 items-center justify-center rounded-sm text-navy-500 hover:bg-navy-100 hover:text-navy-700"
                >
                  <X className="h-4 w-4" />
                </button>
              ) : null}
            </div>
            <Button variant="secondary" className="h-11">
              View all
            </Button>
          </div>
        </div>
      </CardHeader>

      <CardContent className="min-w-0 overflow-x-auto">
        {pageItems.length === 0 ? (
          <div className="flex min-h-[220px] flex-col items-center justify-center rounded-lg border border-dashed border-navy-300 bg-navy-50 p-8 text-center">
            <p className="text-base font-semibold text-navy-900">No orders found</p>
            <p className="mt-1 text-sm text-navy-600">
              Try a different keyword or clear the current search filter.
            </p>
          </div>
        ) : (
          <>
            <table className="min-w-full text-sm">
              <thead>
                <tr className="border-b border-navy-200 bg-navy-50 text-left text-xs uppercase tracking-[0.06em] text-navy-600">
                  <th className="pb-3 pl-4 pr-4 pt-3 font-semibold">
                    <button
                      type="button"
                      className="inline-flex items-center gap-1"
                      onClick={() => handleSort('receiptNumber')}
                    >
                      Receipt
                      <ArrowUpDown className="h-3.5 w-3.5" />
                    </button>
                  </th>
                  <th className="pb-3 pr-4 pt-3 font-semibold">Customer</th>
                  <th className="pb-3 pr-4 pt-3 font-semibold">Items</th>
                  <th className="pb-3 pr-4 pt-3 font-semibold text-right">
                    <button
                      type="button"
                      className="inline-flex items-center gap-1"
                      onClick={() => handleSort('total')}
                    >
                      Total
                      <ArrowUpDown className="h-3.5 w-3.5" />
                    </button>
                  </th>
                  <th className="pb-3 pr-4 pt-3 font-semibold">Status</th>
                  <th className="pb-3 pr-4 pt-3 font-semibold">
                    <button
                      type="button"
                      className="inline-flex items-center gap-1"
                      onClick={() => handleSort('createdAt')}
                    >
                      Time
                      <ArrowUpDown className="h-3.5 w-3.5" />
                    </button>
                  </th>
                </tr>
              </thead>
              <tbody>
                {pageItems.map((order) => (
                  <tr key={order.id} className="border-b border-navy-100 transition hover:bg-navy-50">
                    <td className="mono py-3 pl-4 pr-4 font-medium text-navy-900">{order.receiptNumber}</td>
                    <td className="py-3 pr-4 text-navy-600">{order.customer}</td>
                    <td className="py-3 pr-4 text-navy-900">{order.itemCount}</td>
                    <td className="mono py-3 pr-4 text-right font-semibold text-navy-900">
                      {formatCurrencyVND(order.total)}
                    </td>
                    <td className="py-3 pr-4">
                      <Badge variant={statusToVariant(order.status)}>{order.status}</Badge>
                    </td>
                    <td className="py-3 pr-4 text-navy-600">
                      <span className="inline-flex items-center gap-1">
                        <Clock3 className="h-3.5 w-3.5" />
                        {new Date(order.createdAt).toLocaleTimeString('en-US', {
                          hour: '2-digit',
                          minute: '2-digit',
                        })}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>

            <div className="mt-4 flex flex-col gap-3 border-t border-navy-200 pt-3 text-xs text-navy-600 sm:flex-row sm:items-center sm:justify-between">
              <p>
                Showing {total === 0 ? 0 : startIndex + 1}-{endIndex} of {total} results
              </p>

              <div className="flex items-center gap-2">
                <label htmlFor="page-size" className="text-xs font-medium text-navy-700">
                  Page size
                </label>
                <select
                  id="page-size"
                  value={pageSize}
                  onChange={(event) => {
                    setPageSize(Number(event.target.value))
                    setPage(1)
                  }}
                  className="h-9 rounded-md border border-navy-300 bg-white px-2 text-xs text-navy-800 outline-none transition focus:border-primary-500 focus:ring-2 focus:ring-primary-500/20"
                >
                  {[5, 10, 25, 50].map((size) => (
                    <option key={size} value={size}>
                      {size}
                    </option>
                  ))}
                </select>

                <div className="flex items-center rounded-full border border-navy-300 bg-white p-1">
                  <button
                    type="button"
                    aria-label="Previous page"
                    disabled={safePage <= 1}
                    onClick={() => setPage((prev) => Math.max(1, prev - 1))}
                    className="flex h-8 w-8 items-center justify-center rounded-full text-navy-700 transition hover:bg-navy-100 disabled:opacity-50"
                  >
                    <ChevronLeft className="h-4 w-4" />
                  </button>
                  <span className="px-2 text-xs font-semibold text-navy-800">
                    {safePage}/{totalPages}
                  </span>
                  <button
                    type="button"
                    aria-label="Next page"
                    disabled={safePage >= totalPages}
                    onClick={() => setPage((prev) => Math.min(totalPages, prev + 1))}
                    className="flex h-8 w-8 items-center justify-center rounded-full text-navy-700 transition hover:bg-navy-100 disabled:opacity-50"
                  >
                    <ChevronRight className="h-4 w-4" />
                  </button>
                </div>
              </div>
            </div>
          </>
        )}
      </CardContent>
    </Card>
  )
}
