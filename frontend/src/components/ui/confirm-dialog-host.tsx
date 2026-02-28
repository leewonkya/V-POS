import { useEffect } from 'react'
import { createPortal } from 'react-dom'

import { Button } from '@/components/ui/button'
import { useConfirmStore } from '@/stores/confirm-store'

export function ConfirmDialogHost() {
  const open = useConfirmStore((state) => state.open)
  const options = useConfirmStore((state) => state.options)
  const confirm = useConfirmStore((state) => state.confirm)
  const cancel = useConfirmStore((state) => state.cancel)

  useEffect(() => {
    if (!open) return
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === 'Escape') cancel()
    }
    window.addEventListener('keydown', onKeyDown)
    return () => window.removeEventListener('keydown', onKeyDown)
  }, [cancel, open])

  if (!open || !options) return null

  return createPortal(
    <div className="fixed inset-0 z-[75] flex items-center justify-center p-4">
      <button
        type="button"
        aria-label="Close confirmation dialog"
        className="absolute inset-0 bg-navy-900/40"
        onClick={cancel}
      />
      <div className="surface-card relative z-[76] w-full max-w-md p-5">
        <h3 className="text-lg font-bold text-navy-900">{options.title}</h3>
        {options.description ? <p className="mt-2 text-sm text-navy-600">{options.description}</p> : null}
        <div className="mt-5 flex justify-end gap-2">
          <Button type="button" variant="secondary" onClick={cancel}>
            {options.cancelLabel ?? 'Cancel'}
          </Button>
          <Button type="button" variant={options.variant === 'danger' ? 'danger' : 'primary'} onClick={confirm}>
            {options.confirmLabel ?? 'Confirm'}
          </Button>
        </div>
      </div>
    </div>,
    document.body,
  )
}

