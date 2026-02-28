import { create } from 'zustand'

type ConfirmVariant = 'danger' | 'primary'

export interface ConfirmOptions {
  title: string
  description?: string
  confirmLabel?: string
  cancelLabel?: string
  variant?: ConfirmVariant
}

interface ConfirmState {
  open: boolean
  options: ConfirmOptions | null
  request: (options: ConfirmOptions) => Promise<boolean>
  confirm: () => void
  cancel: () => void
}

let resolvePending: ((value: boolean) => void) | null = null

export const useConfirmStore = create<ConfirmState>((set) => ({
  open: false,
  options: null,
  request: (options) => {
    if (resolvePending) {
      resolvePending(false)
      resolvePending = null
    }
    set({ open: true, options })
    return new Promise<boolean>((resolve) => {
      resolvePending = resolve
    })
  },
  confirm: () => {
    if (resolvePending) {
      resolvePending(true)
      resolvePending = null
    }
    set({ open: false, options: null })
  },
  cancel: () => {
    if (resolvePending) {
      resolvePending(false)
      resolvePending = null
    }
    set({ open: false, options: null })
  },
}))

