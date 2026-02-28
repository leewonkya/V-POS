import { HandCoins, Plus, ShoppingCart, Warehouse } from 'lucide-react'
import { useNavigate } from 'react-router-dom'

import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader } from '@/components/ui/card'

const actions = [
  { id: 'sale', label: 'New Sale', icon: ShoppingCart, hint: 'Open POS terminal' },
  { id: 'product', label: 'Add Product', icon: Plus, hint: 'Create catalog item', to: '/products?create=1' },
  { id: 'stock', label: 'Stock Adjust', icon: Warehouse, hint: 'Reconcile inventory' },
  { id: 'refund', label: 'Process Refund', icon: HandCoins, hint: 'Handle return flow' },
]

export function QuickActions() {
  const navigate = useNavigate()

  return (
    <Card className="animate-fade-up stagger-2 overflow-hidden">
      <CardHeader className="pb-2">
        <h2 className="font-sans text-lg font-bold text-navy-900">Quick Actions</h2>
      </CardHeader>
      <CardContent className="grid grid-cols-1 gap-2 sm:grid-cols-2">
        {actions.map((action) => (
          <Button
            key={action.id}
            variant="secondary"
            className="flex h-auto min-w-0 flex-col items-start gap-2 rounded-2xl py-3 text-left whitespace-normal disabled:cursor-not-allowed"
            disabled={!action.to}
            onClick={() => {
              if (!action.to) return
              navigate(action.to)
            }}
          >
            <action.icon className="h-4 w-4 text-primary-700" />
            <span className="text-xs font-semibold leading-tight text-navy-900">{action.label}</span>
            <span className="text-[11px] font-normal leading-tight text-navy-600">{action.hint}</span>
            {!action.to ? (
              <span className="rounded-md bg-warning/10 px-1.5 py-0.5 text-[10px] font-semibold text-warning">
                Soon
              </span>
            ) : null}
          </Button>
        ))}
      </CardContent>
    </Card>
  )
}
