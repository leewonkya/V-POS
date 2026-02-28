import { ArrowDownRight, ArrowUpRight } from 'lucide-react'

import { Card, CardContent, CardHeader } from '@/components/ui/card'
import type { KpiCard } from '@/features/dashboard/types'
import { cn } from '@/lib/utils'

interface StatCardProps {
  item: KpiCard
  animationClassName?: string
}

export function StatCard({ item, animationClassName }: StatCardProps) {
  const isPositive = item.trend === 'up'
  return (
    <Card className={cn('animate-fade-up', animationClassName)}>
      <CardHeader className="pb-2">
        <p className="text-sm font-medium text-navy-600">{item.label}</p>
      </CardHeader>
      <CardContent className="space-y-2">
        <p className="font-sans text-2xl font-bold text-navy-900">{item.displayValue}</p>
        <div className="flex items-center gap-2 text-xs">
          <span
            className={cn(
              'inline-flex items-center gap-1 rounded-full px-2 py-1 font-semibold',
              isPositive ? 'bg-primary-100 text-primary-800' : 'bg-danger/10 text-danger',
            )}
          >
            {isPositive ? <ArrowUpRight className="h-3.5 w-3.5" /> : <ArrowDownRight className="h-3.5 w-3.5" />}
            {item.deltaPercent}%
          </span>
          <span className="text-navy-600">{item.caption}</span>
        </div>
      </CardContent>
    </Card>
  )
}
