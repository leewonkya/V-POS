import { useToastStore } from '@/stores/toast-store'

export function useToast() {
  const push = useToastStore((state) => state.push)

  return {
    success: (title: string, description?: string) =>
      push({ type: 'success', title, description, durationMs: 2600 }),
    error: (title: string, description?: string) =>
      push({ type: 'error', title, description, durationMs: 4200 }),
    info: (title: string, description?: string) =>
      push({ type: 'info', title, description, durationMs: 3000 }),
  }
}

