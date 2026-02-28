import { X } from 'lucide-react'
import {
  useCallback,
  useEffect,
  type FormEventHandler,
  type ReactNode,
} from 'react'
import { createPortal } from 'react-dom'

import { Button } from '@/components/ui/button'
import { cn } from '@/lib/utils'

type DialogSize = 'md' | 'lg' | 'xl'

const sizeClasses: Record<DialogSize, string> = {
  md: 'max-w-2xl',
  lg: 'max-w-4xl',
  xl: 'max-w-5xl',
}

interface CrudFormDialogProps {
  open: boolean
  onOpenChange: (open: boolean) => void
  title: string
  description?: string
  submitLabel: string
  cancelLabel?: string
  isSubmitting?: boolean
  error?: string
  size?: DialogSize
  onSubmit: FormEventHandler<HTMLFormElement>
  children: ReactNode
}

export function CrudFormDialog({
  open,
  onOpenChange,
  title,
  description,
  submitLabel,
  cancelLabel = 'Cancel',
  isSubmitting = false,
  error,
  size = 'lg',
  onSubmit,
  children,
}: CrudFormDialogProps) {
  const closeDialog = useCallback(() => {
    onOpenChange(false)
  }, [onOpenChange])

  useEffect(() => {
    if (!open) return

    function handleKeyDown(event: KeyboardEvent) {
      if (event.key === 'Escape') {
        closeDialog()
      }
    }

    window.addEventListener('keydown', handleKeyDown)
    return () => window.removeEventListener('keydown', handleKeyDown)
  }, [closeDialog, open])

  if (!open) return null

  const modal = (
    <div className="fixed inset-0 z-[70] flex items-center justify-center p-3 sm:p-4">
      <button
        type="button"
        aria-label="Close dialog overlay"
        className="absolute inset-0 bg-navy-900/40 backdrop-blur-[1px]"
        onClick={closeDialog}
      />

      <div
        role="dialog"
        aria-modal="true"
        className={cn(
          'surface-card relative z-[71] flex max-h-[90vh] w-full min-w-0 flex-col overflow-hidden',
          sizeClasses[size],
        )}
      >
        <div className="flex items-start justify-between gap-3 border-b border-navy-200 px-5 py-4">
          <div className="min-w-0">
            <h3 className="text-lg font-bold text-navy-900">{title}</h3>
            {description ? <p className="mt-0.5 text-sm text-navy-600">{description}</p> : null}
          </div>
          <Button
            type="button"
            variant="ghost"
            size="icon"
            onClick={closeDialog}
            className="h-9 w-9 shrink-0"
            aria-label="Close dialog"
          >
            <X className="h-4 w-4" />
          </Button>
        </div>

        <form className="flex min-h-0 flex-1 flex-col" onSubmit={onSubmit}>
          <div className="min-h-0 flex-1 overflow-y-auto p-5">{children}</div>
          <div className="flex flex-wrap items-center justify-between gap-2 border-t border-navy-200 px-5 py-4">
            {error ? <p className="text-sm text-danger">{error}</p> : <span />}
            <div className="flex items-center gap-2">
              <Button type="button" variant="secondary" onClick={closeDialog}>
                {cancelLabel}
              </Button>
              <Button type="submit" disabled={isSubmitting}>
                {submitLabel}
              </Button>
            </div>
          </div>
        </form>
      </div>
    </div>
  )

  return createPortal(modal, document.body)
}
