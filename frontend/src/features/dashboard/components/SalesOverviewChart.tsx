import { Area, AreaChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'

import { Card, CardContent, CardHeader } from '@/components/ui/card'
import type { SalesPoint } from '@/features/dashboard/types'
import { formatCompactNumber, formatCurrencyVND } from '@/lib/utils'

interface SalesOverviewChartProps {
  data: SalesPoint[]
}

export function SalesOverviewChart({ data }: SalesOverviewChartProps) {
  return (
    <Card className="animate-fade-up min-w-0">
      <CardHeader className="pb-0">
        <div className="flex items-start justify-between gap-4">
          <div>
            <p className="text-xs font-semibold uppercase tracking-[0.16em] text-navy-600/90">
              Revenue Trend
            </p>
            <h2 className="mt-1 font-sans text-xl font-bold text-navy-900">
              Sales Performance
            </h2>
          </div>
          <div className="rounded-xl border border-navy-200 bg-navy-50 px-3 py-1.5 text-xs text-navy-600">
            Real-time sync every 60s
          </div>
        </div>
      </CardHeader>
      <CardContent className="pt-4">
        <div className="h-[320px] w-full">
          <ResponsiveContainer width="100%" height="100%">
            <AreaChart data={data} margin={{ top: 18, right: 10, left: 10, bottom: 0 }}>
              <defs>
                <linearGradient id="revenueFill" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0%" stopColor="var(--primary-500)" stopOpacity={0.35} />
                  <stop offset="95%" stopColor="var(--primary-100)" stopOpacity={0.06} />
                </linearGradient>
              </defs>
              <CartesianGrid stroke="var(--gray-200)" strokeDasharray="5 5" vertical={false} />
              <XAxis dataKey="dateLabel" tickLine={false} axisLine={false} minTickGap={24} />
              <YAxis
                tickLine={false}
                axisLine={false}
                width={55}
                tickFormatter={(value: number) => formatCompactNumber(value)}
              />
              <Tooltip
                contentStyle={{
                  border: 'none',
                  borderRadius: 12,
                  boxShadow: 'var(--shadow-lg)',
                  backgroundColor: 'var(--gray-900)',
                  color: 'var(--white)',
                }}
                itemStyle={{ color: 'var(--white)' }}
                formatter={(value) => formatCurrencyVND(Number(value ?? 0))}
              />
              <Area
                type="monotone"
                dataKey="target"
                stroke="var(--gray-400)"
                strokeWidth={1.6}
                strokeDasharray="6 5"
                fillOpacity={0}
                activeDot={false}
              />
              <Area
                type="monotone"
                dataKey="revenue"
                stroke="var(--primary-500)"
                strokeWidth={2.6}
                fill="url(#revenueFill)"
                activeDot={{ r: 4, fill: 'var(--primary-700)' }}
              />
            </AreaChart>
          </ResponsiveContainer>
        </div>
      </CardContent>
    </Card>
  )
}
