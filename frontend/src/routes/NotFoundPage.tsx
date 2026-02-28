import { AlertTriangle } from 'lucide-react'

export function NotFoundPage() {
  return (
    <div className="mx-auto flex max-w-xl flex-col items-center gap-3 rounded-3xl border border-navy-200 bg-white p-12 text-center shadow-horizon-md">
      <AlertTriangle className="h-10 w-10 text-warning" />
      <h1 className="text-2xl font-bold">Page Not Found</h1>
      <p className="text-navy-600">
        This route is not available yet. The admin dashboard is ready as the first module.
      </p>
    </div>
  )
}

