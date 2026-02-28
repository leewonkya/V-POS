import { TrendingUp } from 'lucide-react'

import { Card, CardContent, CardHeader } from '@/components/ui/card'
import type { TopSellingProduct } from '@/features/dashboard/types'
import { formatCurrencyVND } from '@/lib/utils'

interface TopSellingProductsProps {
  items: TopSellingProduct[]
}

export function TopSellingProducts({ items }: TopSellingProductsProps) {
  return (
    <Card className="animate-fade-up stagger-3">
      <CardHeader className="pb-2">
        <div className="flex items-center justify-between">
          <h2 className="font-sans text-lg font-bold text-navy-900">Top Selling Products</h2>
          <span className="inline-flex items-center gap-1 rounded-full bg-primary-100 px-2.5 py-1 text-xs font-semibold text-primary-800">
            <TrendingUp className="h-3.5 w-3.5" />
            Hot list
          </span>
        </div>
      </CardHeader>
      <CardContent className="space-y-3">
        {items.map((item) => (
          <div key={item.id} className="flex items-center gap-3 rounded-lg border border-navy-200 bg-white p-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-md bg-primary-100 text-sm font-bold text-primary-700">
              {item.name
                .split(' ')
                .slice(0, 2)
                .map((part) => part.charAt(0))
                .join('')
                .toUpperCase()}
            </div>
            <div className="min-w-0 flex-1">
              <p className="truncate text-sm font-semibold text-navy-900">{item.name}</p>
              <p className="mono text-[11px] text-navy-600">{item.sku}</p>
            </div>
            <div className="text-right">
              <p className="mono text-sm font-semibold text-navy-900">{item.soldUnits} sold</p>
              <p className="mono text-xs text-primary-700">{formatCurrencyVND(item.revenue)}</p>
            </div>
          </div>
        ))}
      </CardContent>
    </Card>
  )
}

