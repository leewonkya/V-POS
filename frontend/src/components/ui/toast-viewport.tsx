import { CheckCircle2, Info, XCircle } from 'lucide-react'
import { useEffect } from 'react'
import { createPortal } from 'react-dom'

import { Button } from '@/components/ui/button'
import { cn } from '@/lib/utils'
import { useToastStore, type ToastItem } from '@/stores/toast-store'

function ToastCard({ item }: { item: ToastItem }) {
  const remove = useToastStore((state) => state.remove)

  useEffect(() => {
    const timeout = setTimeout(() => remove(item.id), item.durationMs ?? 3000)
    return () => clearTimeout(timeout)
  }, [item.durationMs, item.id, remove])

  return (
    <div
      className={cn(
        'surface-card pointer-events-auto flex min-w-[280px] max-w-[380px] items-start gap-3 p-3',
        item.type === 'success' && 'border-primary-300',
        item.type === 'error' && 'border-danger/30',
        item.type === 'info' && 'border-info/30',
      )}
      role="status"
      aria-live="polite"
    >
      <div className="mt-0.5">
        {item.type === 'success' ? (
          <CheckCircle2 className="h-4 w-4 text-primary-700" />
        ) : item.type === 'error' ? (
          <XCircle className="h-4 w-4 text-danger" />
        ) : (
          <Info className="h-4 w-4 text-info" />
        )}
      </div>
      <div className="min-w-0 flex-1">
        <p className="text-sm font-semibold text-navy-900">{item.title}</p>
        {item.description ? <p className="mt-0.5 text-xs text-navy-600">{item.description}</p> : null}
      </div>
      <Button
        type="button"
        variant="ghost"
        size="icon"
        className="h-7 w-7"
        onClick={() => remove(item.id)}
        aria-label="Dismiss toast"
      >
        <span className="text-sm leading-none">x</span>
      </Button>
    </div>
  )
}

export function ToastViewport() {
  const toasts = useToastStore((state) => state.toasts)

  if (toasts.length === 0) return null

  return createPortal(
    <div className="pointer-events-none fixed right-4 top-4 z-[80] flex max-h-[calc(100vh-32px)] flex-col gap-2 overflow-auto">
      {toasts.map((item) => (
        <ToastCard key={item.id} item={item} />
      ))}
    </div>,
    document.body,
  )
}

