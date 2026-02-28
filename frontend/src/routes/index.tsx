import { lazy, Suspense, type ReactElement } from 'react'
import { createBrowserRouter } from 'react-router-dom'

import { AdminLayout } from '@/layouts/AdminLayout'
import { NotFoundPage } from '@/routes/NotFoundPage'
import { RequireAuth } from '@/routes/RequireAuth'

const AdminDashboardPage = lazy(async () => {
  const module = await import('@/features/dashboard/pages/AdminDashboardPage')
  return { default: module.AdminDashboardPage }
})

const CategoriesPage = lazy(async () => {
  const module = await import('@/features/categories/pages/CategoriesPage')
  return { default: module.CategoriesPage }
})

const ProductsPage = lazy(async () => {
  const module = await import('@/features/products/pages/ProductsPage')
  return { default: module.ProductsPage }
})

const SuppliersPage = lazy(async () => {
  const module = await import('@/features/suppliers/pages/SuppliersPage')
  return { default: module.SuppliersPage }
})

const CustomersPage = lazy(async () => {
  const module = await import('@/features/customers/pages/CustomersPage')
  return { default: module.CustomersPage }
})

const LoginPage = lazy(async () => {
  const module = await import('@/features/auth/pages/LoginPage')
  return { default: module.LoginPage }
})

function routeFallback(label: string) {
  return (
    <div className="mx-4 rounded-3xl border border-navy-200 bg-white p-8 text-navy-600">
      Loading {label}...
    </div>
  )
}

function withSuspense(element: ReactElement, label: string) {
  return <Suspense fallback={routeFallback(label)}>{element}</Suspense>
}

export const router = createBrowserRouter([
  {
    path: '/login',
    element: withSuspense(<LoginPage />, 'login'),
    errorElement: <NotFoundPage />,
  },
  {
    element: <RequireAuth />,
    children: [
      {
        path: '/',
        element: <AdminLayout />,
        children: [
          { index: true, element: withSuspense(<AdminDashboardPage />, 'dashboard') },
          { path: 'categories', element: withSuspense(<CategoriesPage />, 'categories') },
          { path: 'products', element: withSuspense(<ProductsPage />, 'products') },
          { path: 'suppliers', element: withSuspense(<SuppliersPage />, 'suppliers') },
          { path: 'customers', element: withSuspense(<CustomersPage />, 'customers') },
        ],
      },
    ],
    errorElement: <NotFoundPage />,
  },
])
