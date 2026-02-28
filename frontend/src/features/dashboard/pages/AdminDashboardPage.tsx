import { RotateCw } from 'lucide-react'
import { useMemo } from 'react'

import { Button } from '@/components/ui/button'
import { Card, CardContent } from '@/components/ui/card'
import { Skeleton } from '@/components/ui/skeleton'
import { useDashboardSnapshot } from '@/features/dashboard/api/dashboard-api'
import { LowStockPanel } from '@/features/dashboard/components/LowStockPanel'
import { PaymentMethodChart } from '@/features/dashboard/components/PaymentMethodChart'
import { QuickActions } from '@/features/dashboard/components/QuickActions'
import { RecentOrdersTable } from '@/features/dashboard/components/RecentOrdersTable'
import { SalesOverviewChart } from '@/features/dashboard/components/SalesOverviewChart'
import { StatCard } from '@/features/dashboard/components/StatCard'
import { TopSellingProducts } from '@/features/dashboard/components/TopSellingProducts'
import type { SalesPoint } from '@/features/dashboard/types'
import { cn } from '@/lib/utils'
import { useUiStore, type DashboardRange } from '@/stores/ui-store'

const rangeOptions: { key: DashboardRange; label: string }[] = [
  { key: '7d', label: '7 Days' },
  { key: '30d', label: '30 Days' },
  { key: '90d', label: '90 Days' },
]

function filterSeriesByRange(data: SalesPoint[], range: DashboardRange) {
  switch (range) {
    case '7d':
      return data.slice(-7)
    case '30d':
      return data.slice(-30)
    case '90d':
      return data
    default:
      return data
  }
}

export function AdminDashboardPage() {
  const selectedRange = useUiStore((state) => state.dashboardRange)
  const setRange = useUiStore((state) => state.setDashboardRange)
  const { data, isPending, isError, refetch, isFetching } = useDashboardSnapshot()

  const selectedSeries = useMemo(() => {
    if (!data) return []
    return filterSeriesByRange(data.salesSeries, selectedRange)
  }, [data, selectedRange])

  if (isPending) {
    return (
      <div className="space-y-4">
        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
          {Array.from({ length: 4 }).map((_, index) => (
            <Card key={index}>
              <CardContent className="space-y-3 p-5">
                <Skeleton className="h-4 w-28" />
                <Skeleton className="h-8 w-40" />
                <Skeleton className="h-4 w-48" />
              </CardContent>
            </Card>
          ))}
        </div>
        <Card>
          <CardContent className="p-5">
            <Skeleton className="h-[300px] w-full" />
          </CardContent>
        </Card>
      </div>
    )
  }

  if (isError || !data) {
    return (
      <Card>
        <CardContent className="flex flex-col items-center gap-3 p-10 text-center">
          <h2 className="font-sans text-xl font-bold text-navy-900">Cannot load dashboard</h2>
          <p className="max-w-md text-navy-600">
            There was an issue fetching metrics. Retry now or check your API connection settings.
          </p>
          <Button onClick={() => void refetch()}>Retry</Button>
        </CardContent>
      </Card>
    )
  }

  const generatedAt = new Date(data.generatedAt).toLocaleTimeString('en-US', {
    hour: '2-digit',
    minute: '2-digit',
  })

  return (
    <div className="min-w-0 space-y-4">
      <div className="surface-card animate-fade-up flex flex-col gap-4 px-5 py-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <p className="text-xs font-semibold uppercase tracking-[0.16em] text-navy-600/90">
            Overview
          </p>
          <h2 className="font-sans text-2xl font-bold text-navy-900">
            Farm Business Dashboard
          </h2>
          <p className="text-sm text-navy-600">
            Live operational summary across POS, inventory, and payment flow.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <div className="rounded-xl border border-navy-200 bg-navy-50 p-1">
            {rangeOptions.map((option) => (
              <Button
                key={option.key}
                variant={selectedRange === option.key ? 'primary' : 'ghost'}
                size="sm"
                className={cn('rounded-lg', selectedRange !== option.key && 'text-navy-600')}
                onClick={() => setRange(option.key)}
              >
                {option.label}
              </Button>
            ))}
          </div>
          <Button
            variant="secondary"
            size="sm"
            className={cn(isFetching && 'opacity-80')}
            onClick={() => void refetch()}
          >
            <RotateCw className={cn('mr-1 h-3.5 w-3.5', isFetching && 'animate-spin')} />
            Refresh
          </Button>
        </div>
      </div>

      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
        {data.kpis.map((item, index) => (
          <StatCard
            key={item.id}
            item={item}
            animationClassName={cn(
              index === 0 && 'stagger-1',
              index === 1 && 'stagger-2',
              index === 2 && 'stagger-3',
              index === 3 && 'stagger-4',
            )}
          />
        ))}
      </div>

      <div className="grid gap-4 xl:grid-cols-[minmax(0,2fr)_minmax(0,1fr)]">
        <SalesOverviewChart data={selectedSeries} />
        <div className="min-w-0 space-y-4">
          <PaymentMethodChart data={data.paymentBreakdown} />
          <QuickActions />
        </div>
      </div>

      <div className="grid gap-4 xl:grid-cols-[minmax(0,2fr)_minmax(0,1fr)]">
        <RecentOrdersTable items={data.recentOrders} />
        <div className="min-w-0 space-y-4">
          <TopSellingProducts items={data.topSellingProducts} />
          <LowStockPanel items={data.lowStockItems} />
        </div>
      </div>

      <p className="pb-2 text-right text-xs text-navy-600">Last sync at {generatedAt}</p>
    </div>
  )
}
