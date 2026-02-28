import { Cell, Pie, PieChart, ResponsiveContainer, Tooltip } from 'recharts'

import { Card, CardContent, CardHeader } from '@/components/ui/card'
import type { PaymentBreakdown } from '@/features/dashboard/types'
import { formatCurrencyVND } from '@/lib/utils'

interface PaymentMethodChartProps {
  data: PaymentBreakdown[]
}

const METHOD_COLORS: Record<PaymentBreakdown['method'], string> = {
  Cash: 'var(--primary-500)',
  'Bank Transfer': 'var(--secondary-500)',
  'E-Wallet': 'var(--info)',
}

export function PaymentMethodChart({ data }: PaymentMethodChartProps) {
  return (
    <Card className="animate-fade-up stagger-2">
      <CardHeader className="pb-2">
        <h2 className="font-sans text-lg font-bold text-navy-900">Payment Mix</h2>
        <p className="text-sm text-navy-600">Distribution of methods over the selected range</p>
      </CardHeader>
      <CardContent>
        <div className="h-[260px] w-full">
          <ResponsiveContainer width="100%" height="100%">
            <PieChart>
              <Pie
                data={data}
                dataKey="amount"
                nameKey="method"
                cx="50%"
                cy="50%"
                innerRadius={62}
                outerRadius={94}
                paddingAngle={4}
              >
                {data.map((entry) => (
                  <Cell key={entry.method} fill={METHOD_COLORS[entry.method]} />
                ))}
              </Pie>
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
            </PieChart>
          </ResponsiveContainer>
        </div>

        <div className="space-y-2">
          {data.map((item) => (
            <div key={item.method} className="flex items-center justify-between rounded-xl bg-navy-50 px-3 py-2">
              <div className="flex items-center gap-2">
                <span className="h-2.5 w-2.5 rounded-full" style={{ background: METHOD_COLORS[item.method] }} />
                <span className="text-sm text-navy-900">{item.method}</span>
              </div>
              <div className="text-right">
                <p className="text-sm font-semibold text-navy-900">{item.sharePercent}%</p>
                <p className="text-xs text-navy-600">{formatCurrencyVND(item.amount)}</p>
              </div>
            </div>
          ))}
        </div>
      </CardContent>
    </Card>
  )
}
