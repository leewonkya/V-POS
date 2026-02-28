import { useQuery } from '@tanstack/react-query'

import type { DashboardSnapshot, SalesPoint } from '@/features/dashboard/types'
import { formatCurrencyVND } from '@/lib/utils'

const DASHBOARD_QUERY_KEY = ['dashboard', 'snapshot'] as const

function buildSeries(days: number): SalesPoint[] {
  const today = new Date()
  return Array.from({ length: days }).map((_, index) => {
    const date = new Date(today)
    date.setDate(today.getDate() - (days - index - 1))

    const baseline = 21_000_000
    const wave = Math.sin(index / 3.1) * 3_400_000
    const weekendBoost = date.getDay() === 0 || date.getDay() === 6 ? 2_100_000 : 0
    const jitter = (index % 5) * 220_000
    const revenue = Math.max(9_500_000, Math.round(baseline + wave + weekendBoost + jitter))

    return {
      dateLabel: date.toLocaleDateString('en-US', { month: 'short', day: 'numeric' }),
      revenue,
      target: 24_000_000,
      orders: Math.max(55, Math.round(revenue / 315_000)),
    }
  })
}

const salesSeries = buildSeries(90)
const monthlyRevenue = salesSeries.slice(-30).reduce((sum, point) => sum + point.revenue, 0)
const monthlyOrders = salesSeries.slice(-30).reduce((sum, point) => sum + point.orders, 0)

const snapshot: DashboardSnapshot = {
  generatedAt: new Date().toISOString(),
  kpis: [
    {
      id: 'revenue',
      label: 'Monthly Revenue',
      value: monthlyRevenue,
      displayValue: formatCurrencyVND(monthlyRevenue),
      deltaPercent: 14.2,
      trend: 'up',
      caption: 'Compared with previous month',
    },
    {
      id: 'orders',
      label: 'Orders (30d)',
      value: monthlyOrders,
      displayValue: monthlyOrders.toLocaleString('en-US'),
      deltaPercent: 9.1,
      trend: 'up',
      caption: 'Higher checkout volume',
    },
    {
      id: 'avg-order',
      label: 'Average Order Value',
      value: Math.round(monthlyRevenue / monthlyOrders),
      displayValue: formatCurrencyVND(Math.round(monthlyRevenue / monthlyOrders)),
      deltaPercent: 2.8,
      trend: 'up',
      caption: 'Healthy basket growth',
    },
    {
      id: 'refund-rate',
      label: 'Refund Rate',
      value: 1.6,
      displayValue: '1.6%',
      deltaPercent: 0.4,
      trend: 'down',
      caption: 'Lower than last period',
    },
  ],
  salesSeries,
  paymentBreakdown: [
    { method: 'Cash', amount: 198_200_000, sharePercent: 42 },
    { method: 'Bank Transfer', amount: 154_900_000, sharePercent: 33 },
    { method: 'E-Wallet', amount: 119_300_000, sharePercent: 25 },
  ],
  topSellingProducts: [
    {
      id: 'tp-001',
      name: 'Fresh Passion Fruit Box',
      sku: 'PRD-08112',
      soldUnits: 164,
      revenue: 37_720_000,
    },
    {
      id: 'tp-002',
      name: 'Organic Egg Pack (30)',
      sku: 'PRD-91820',
      soldUnits: 149,
      revenue: 22_350_000,
    },
    {
      id: 'tp-003',
      name: 'Cold-Pressed Avocado Oil',
      sku: 'PRD-56011',
      soldUnits: 103,
      revenue: 30_900_000,
    },
    {
      id: 'tp-004',
      name: 'Farm Honey Premium Jar',
      sku: 'PRD-66103',
      soldUnits: 92,
      revenue: 21_344_000,
    },
  ],
  lowStockItems: [
    {
      id: 'ls-001',
      name: 'Arabica Beans Premium 1KG',
      sku: 'PRD-21903',
      inStock: 5,
      threshold: 20,
      location: 'Main Warehouse',
    },
    {
      id: 'ls-002',
      name: 'Receipt Thermal Roll 80mm',
      sku: 'PRD-10218',
      inStock: 11,
      threshold: 40,
      location: 'Storefront',
    },
    {
      id: 'ls-003',
      name: 'Milk Tea Concentrate',
      sku: 'PRD-55911',
      inStock: 7,
      threshold: 18,
      location: 'Cold Storage',
    },
    {
      id: 'ls-004',
      name: 'Brown Sugar Syrup',
      sku: 'PRD-66320',
      inStock: 9,
      threshold: 25,
      location: 'Main Warehouse',
    },
  ],
  recentOrders: [
    {
      id: 'r-1',
      receiptNumber: 'REC-20260228-0098',
      customer: 'Walk-in Guest',
      itemCount: 3,
      total: 324_000,
      status: 'PAID',
      paymentMethod: 'Cash',
      createdAt: '2026-02-28T08:24:00.000Z',
    },
    {
      id: 'r-2',
      receiptNumber: 'REC-20260228-0097',
      customer: 'An Nguyen',
      itemCount: 7,
      total: 1_126_000,
      status: 'PAID',
      paymentMethod: 'Bank Transfer',
      createdAt: '2026-02-28T08:11:00.000Z',
    },
    {
      id: 'r-3',
      receiptNumber: 'REC-20260228-0096',
      customer: 'Thanh Le',
      itemCount: 2,
      total: 176_000,
      status: 'PENDING',
      paymentMethod: 'E-Wallet',
      createdAt: '2026-02-28T08:05:00.000Z',
    },
    {
      id: 'r-4',
      receiptNumber: 'REC-20260228-0095',
      customer: 'Linh Tran',
      itemCount: 5,
      total: 755_000,
      status: 'REFUNDED',
      paymentMethod: 'Bank Transfer',
      createdAt: '2026-02-28T07:58:00.000Z',
    },
  ],
}

async function fetchDashboardSnapshot(): Promise<DashboardSnapshot> {
  await new Promise((resolve) => {
    setTimeout(resolve, 240)
  })
  return snapshot
}

export function useDashboardSnapshot() {
  return useQuery({
    queryKey: DASHBOARD_QUERY_KEY,
    queryFn: fetchDashboardSnapshot,
    refetchInterval: 60_000,
  })
}
