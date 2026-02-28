import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import type { PropsWithChildren } from 'react'

import { AuthBootstrap } from '@/app/AuthBootstrap'
import { ConfirmDialogHost } from '@/components/ui/confirm-dialog-host'
import { ToastViewport } from '@/components/ui/toast-viewport'

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 60_000,
      gcTime: 10 * 60_000,
      retry: 1,
      refetchOnWindowFocus: false,
    },
  },
})

export function AppProviders({ children }: PropsWithChildren) {
  return (
    <QueryClientProvider client={queryClient}>
      <AuthBootstrap>
        {children}
        <ConfirmDialogHost />
        <ToastViewport />
      </AuthBootstrap>
    </QueryClientProvider>
  )
}
