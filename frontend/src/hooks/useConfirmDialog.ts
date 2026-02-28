import type { ConfirmOptions } from '@/stores/confirm-store'
import { useConfirmStore } from '@/stores/confirm-store'

export function useConfirmDialog() {
  const request = useConfirmStore((state) => state.request)
  return (options: ConfirmOptions) => request(options)
}

