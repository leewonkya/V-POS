import { AlertTriangle } from 'lucide-react'

import { Badge } from '@/components/ui/badge'
import { Card, CardContent, CardHeader } from '@/components/ui/card'
import type { LowStockItem } from '@/features/dashboard/types'

interface LowStockPanelProps {
  items: LowStockItem[]
}

export function LowStockPanel({ items }: LowStockPanelProps) {
  return (
    <Card className="animate-fade-up stagger-4">
      <CardHeader className="pb-2">
        <div className="flex items-center justify-between">
          <h2 className="font-sans text-lg font-bold text-navy-900">Low Stock Alerts</h2>
          <Badge variant="warning">{items.length} items</Badge>
        </div>
      </CardHeader>
      <CardContent className="space-y-3">
        {items.map((item) => {
          const ratio = Math.max(0, Math.min(100, (item.inStock / item.threshold) * 100))
          return (
            <div key={item.id} className="rounded-lg border border-navy-200 bg-navy-50 p-3">
              <div className="mb-1 flex items-start justify-between gap-3">
                <div>
                  <p className="font-medium text-navy-900">{item.name}</p>
                  <p className="text-xs text-navy-600">
                    {item.sku} - {item.location}
                  </p>
                </div>
                <span className="inline-flex items-center gap-1 rounded-full bg-secondary-100 px-2 py-1 text-xs font-semibold text-secondary-900">
                  <AlertTriangle className="h-3.5 w-3.5" />
                  {item.inStock} left
                </span>
              </div>
              <div className="h-2 rounded-full bg-navy-200">
                <div
                  className="h-2 rounded-full bg-gradient-to-r from-secondary-500 to-primary-500"
                  style={{ width: `${ratio}%` }}
                />
              </div>
              <p className="mt-1 text-xs text-navy-600">Threshold: {item.threshold} units</p>
            </div>
          )
        })}
      </CardContent>
    </Card>
  )
}

