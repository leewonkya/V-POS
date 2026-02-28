import { zodResolver } from '@hookform/resolvers/zod'
import { LogIn } from 'lucide-react'
import { useMemo } from 'react'
import { useForm } from 'react-hook-form'
import { Navigate, useNavigate, useSearchParams } from 'react-router-dom'

import { useLogin } from '@/features/auth/api/auth-api'
import { type LoginFormValues, loginFormSchema } from '@/features/auth/validators'
import { useToast } from '@/hooks/useToast'
import { getApiErrorMessage } from '@/lib/utils'
import { useAuthStore } from '@/stores/auth-store'

export function LoginPage() {
  const [searchParams] = useSearchParams()
  const navigate = useNavigate()
  const setSession = useAuthStore((state) => state.setSession)
  const initialized = useAuthStore((state) => state.initialized)
  const accessToken = useAuthStore((state) => state.accessToken)
  const loginMutation = useLogin()
  const toast = useToast()

  const redirectPath = useMemo(() => {
    const redirect = searchParams.get('redirect')
    if (!redirect) return '/'
    return redirect.startsWith('/') ? redirect : '/'
  }, [searchParams])

  const form = useForm<LoginFormValues>({
    resolver: zodResolver(loginFormSchema),
    defaultValues: {
      username: '',
      password: '',
    },
  })

  if (initialized && accessToken) {
    return <Navigate to={redirectPath} replace />
  }

  async function submit(values: LoginFormValues) {
    const session = await loginMutation.mutateAsync({
      username: values.username.trim(),
      password: values.password,
    })
    setSession(session)
    toast.success('Login successful')
    navigate(redirectPath, { replace: true })
  }

  return (
    <div className="flex min-h-screen items-center justify-center bg-gradient-to-br from-primary-100 via-navy-50 to-secondary-100 p-4">
      <div className="surface-card w-full max-w-md p-6 sm:p-7">
        <p className="text-xs font-semibold uppercase tracking-[0.16em] text-navy-600">MiniPOS</p>
        <h1 className="mt-2 text-2xl font-bold text-navy-900">Sign In</h1>
        <p className="mt-1 text-sm text-navy-600">Use your account to access admin dashboard.</p>

        <form
          className="mt-6 space-y-4"
          onSubmit={form.handleSubmit(async (values) => {
            await submit(values)
          })}
        >
          <div className="space-y-1">
            <label className="text-sm font-medium text-navy-800">Username or Email</label>
            <input
              className="h-11 w-full rounded-md border border-navy-300 bg-white px-3 text-sm text-navy-900 outline-none transition placeholder:text-navy-500 focus:border-primary-500 focus:ring-2 focus:ring-primary-500/20"
              placeholder="admin"
              {...form.register('username')}
            />
            {form.formState.errors.username ? (
              <p className="text-xs text-danger">{form.formState.errors.username.message}</p>
            ) : null}
          </div>

          <div className="space-y-1">
            <label className="text-sm font-medium text-navy-800">Password</label>
            <input
              type="password"
              className="h-11 w-full rounded-md border border-navy-300 bg-white px-3 text-sm text-navy-900 outline-none transition placeholder:text-navy-500 focus:border-primary-500 focus:ring-2 focus:ring-primary-500/20"
              placeholder="********"
              {...form.register('password')}
            />
            {form.formState.errors.password ? (
              <p className="text-xs text-danger">{form.formState.errors.password.message}</p>
            ) : null}
          </div>

          {loginMutation.error ? (
            <p className="text-sm text-danger">{getApiErrorMessage(loginMutation.error, 'Login failed')}</p>
          ) : null}

          <button
            type="submit"
            className="inline-flex h-11 w-full items-center justify-center rounded-md bg-primary-500 px-4 text-sm font-semibold text-white shadow-horizon-sm transition hover:bg-primary-600 disabled:opacity-60"
            disabled={loginMutation.isPending}
          >
            <LogIn className="mr-2 h-4 w-4" />
            {loginMutation.isPending ? 'Signing in...' : 'Sign In'}
          </button>
        </form>
      </div>
    </div>
  )
}

