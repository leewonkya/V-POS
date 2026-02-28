export type KpiTrend = 'up' | 'down'

export interface KpiCard {
  id: string
  label: string
  value: number
  displayValue: string
  deltaPercent: number
  trend: KpiTrend
  caption: string
}

export interface SalesPoint {
  dateLabel: string
  revenue: number
  target: number
  orders: number
}

export interface PaymentBreakdown {
  method: 'Cash' | 'Bank Transfer' | 'E-Wallet'
  amount: number
  sharePercent: number
}

export interface LowStockItem {
  id: string
  name: string
  sku: string
  inStock: number
  threshold: number
  location: string
}

export type OrderStatus = 'PAID' | 'PENDING' | 'REFUNDED'

export interface RecentOrder {
  id: string
  receiptNumber: string
  customer: string
  itemCount: number
  total: number
  status: OrderStatus
  paymentMethod: 'Cash' | 'Bank Transfer' | 'E-Wallet'
  createdAt: string
}

export interface TopSellingProduct {
  id: string
  name: string
  sku: string
  soldUnits: number
  revenue: number
}

export interface DashboardSnapshot {
  generatedAt: string
  kpis: KpiCard[]
  salesSeries: SalesPoint[]
  paymentBreakdown: PaymentBreakdown[]
  topSellingProducts: TopSellingProduct[]
  lowStockItems: LowStockItem[]
  recentOrders: RecentOrder[]
}
