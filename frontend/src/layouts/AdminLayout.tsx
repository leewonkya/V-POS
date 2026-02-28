import {
  Bell,
  Boxes,
  ChartColumnIncreasing,
  ChevronRight,
  CircleUserRound,
  ClipboardList,
  LayoutDashboard,
  LogOut,
  Menu,
  MoonStar,
  Search,
  Settings2,
  ShoppingCart,
  Tags,
  Truck,
  Users,
  Warehouse,
  X,
} from 'lucide-react'
import { useMemo, type ComponentType } from 'react'
import { NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom'

import { Button } from '@/components/ui/button'
import { useLogout } from '@/features/auth/api/auth-api'
import { useToast } from '@/hooks/useToast'
import { cn } from '@/lib/utils'
import { useAuthStore } from '@/stores/auth-store'
import { useUiStore } from '@/stores/ui-store'

type NavItem = {
  id: string
  label: string
  icon: ComponentType<{ className?: string }>
  to?: string
}

const mainNavItems: NavItem[] = [
  { id: 'dashboard', label: 'Dashboard', icon: LayoutDashboard, to: '/' },
  { id: 'categories', label: 'Categories', icon: Tags, to: '/categories' },
  { id: 'products', label: 'Products', icon: Boxes, to: '/products' },
  { id: 'suppliers', label: 'Suppliers', icon: Truck, to: '/suppliers' },
  { id: 'customers', label: 'Customers', icon: Users, to: '/customers' },
  { id: 'orders', label: 'Orders', icon: ClipboardList },
  { id: 'inventory', label: 'Inventory', icon: Warehouse },
  { id: 'analytics', label: 'Reports', icon: ChartColumnIncreasing },
]

const quickPanelItems: NavItem[] = [
  { id: 'sales', label: 'POS Terminal', icon: ShoppingCart },
  { id: 'profile', label: 'Admin Profile', icon: CircleUserRound },
]

const pageMetaByPath: Record<string, { breadcrumb: string; title: string }> = {
  '/': { breadcrumb: 'Pages / Dashboard', title: 'Main Dashboard' },
  '/categories': { breadcrumb: 'Pages / Categories', title: 'Category Management' },
  '/products': { breadcrumb: 'Pages / Products', title: 'Product Management' },
  '/suppliers': { breadcrumb: 'Pages / Suppliers', title: 'Supplier Management' },
  '/customers': { breadcrumb: 'Pages / Customers', title: 'Customer Management' },
}

function SidebarContent({ onNavigate }: { onNavigate: () => void }) {
  const navClasses =
    'group relative flex h-11 w-full items-center gap-3 rounded-md border border-transparent px-3 text-sm font-medium text-navy-600 transition-all hover:border-navy-200 hover:bg-navy-50 hover:text-navy-900'
  const disabledClasses = 'cursor-not-allowed opacity-60'

  return (
    <div className="flex h-full flex-col p-4">
      <div className="mb-8 flex items-center gap-3 px-1">
        <div className="flex h-11 w-11 items-center justify-center rounded-2xl bg-primary-700 text-white shadow-md">
          <LayoutDashboard className="h-5 w-5" />
        </div>
        <div>
          <p className="font-sans text-lg font-bold text-navy-900">MiniPOS</p>
          <p className="text-xs text-navy-600">Admin Console</p>
        </div>
      </div>

      <p className="mb-2 px-2 text-[11px] font-semibold uppercase tracking-[0.18em] text-navy-600/80">
        Navigation
      </p>
      <nav className="space-y-1">
        {mainNavItems.map((item) =>
          item.to ? (
            <NavLink
              key={item.id}
              to={item.to}
              onClick={onNavigate}
              end
              className={({ isActive }) =>
                cn(
                  navClasses,
                  isActive &&
                    'border-primary-200 bg-primary-50 text-primary-700 before:absolute before:left-0 before:top-1.5 before:h-8 before:w-1 before:rounded-r-full before:bg-primary-500',
                )
              }
            >
              <item.icon className="h-4 w-4" />
              <span>{item.label}</span>
            </NavLink>
          ) : (
            <button key={item.id} type="button" className={cn(navClasses, disabledClasses)}>
              <item.icon className="h-4 w-4" />
              <span>{item.label}</span>
              <span className="ml-auto rounded-md bg-warning/10 px-1.5 py-0.5 text-[10px] font-semibold text-warning">
                Soon
              </span>
            </button>
          ),
        )}
      </nav>

      <div className="mt-8 rounded-2xl border border-navy-200 bg-navy-50 p-4">
        <p className="mb-3 text-[11px] font-semibold uppercase tracking-[0.16em] text-navy-600/80">
          Quick Access
        </p>
        <div className="space-y-1">
          {quickPanelItems.map((item) => (
            <button key={item.id} type="button" className={cn(navClasses, disabledClasses)}>
              <item.icon className="h-4 w-4" />
              <span>{item.label}</span>
              <ChevronRight className="ml-auto h-4 w-4 text-navy-600" />
            </button>
          ))}
        </div>
      </div>
    </div>
  )
}

export function AdminLayout() {
  const sidebarOpen = useUiStore((state) => state.sidebarOpen)
  const toggleSidebar = useUiStore((state) => state.toggleSidebar)
  const closeSidebar = useUiStore((state) => state.closeSidebar)
  const user = useAuthStore((state) => state.user)
  const refreshToken = useAuthStore((state) => state.refreshToken)
  const clearSession = useAuthStore((state) => state.clearSession)
  const logoutMutation = useLogout()
  const toast = useToast()
  const navigate = useNavigate()
  const location = useLocation()
  const now = useMemo(() => new Date().toLocaleDateString('en-US'), [])
  const pageMeta = useMemo(() => {
    return pageMetaByPath[location.pathname] ?? pageMetaByPath['/']
  }, [location.pathname])

  async function onLogout() {
    try {
      if (refreshToken) {
        await logoutMutation.mutateAsync({ refresh_token: refreshToken })
      }
    } catch {
      // Ignore network/API logout failures and clear local session anyway.
    } finally {
      clearSession()
      toast.info('Signed out')
      navigate('/login', { replace: true })
    }
  }

  return (
    <div className="min-h-screen overflow-x-clip">
      <div className="mx-auto grid min-h-screen max-w-[1600px] grid-cols-1 lg:grid-cols-[280px_1fr]">
        <aside className="surface-card m-4 hidden overflow-hidden lg:block">
          <SidebarContent onNavigate={closeSidebar} />
        </aside>

        <div className="relative min-w-0">
          <header className="surface-card mx-4 mt-4 flex min-h-[86px] items-center justify-between gap-3 px-4 py-3 lg:px-5">
            <div className="flex min-w-0 items-center gap-3">
              <Button
                aria-label="Toggle sidebar"
                variant="ghost"
                size="icon"
                className="lg:hidden"
                onClick={toggleSidebar}
              >
                <Menu className="h-5 w-5" />
              </Button>
              <div className="min-w-0">
                <p className="truncate text-[10px] font-semibold uppercase tracking-[0.2em] text-navy-500">
                  {pageMeta.breadcrumb}
                </p>
                <h1 className="truncate font-sans text-[34px] font-bold leading-[1.05] text-navy-800 sm:text-[36px]">
                  {pageMeta.title}
                </h1>
              </div>
            </div>

            <div className="ml-2 hidden items-center gap-2 rounded-full border border-navy-200 bg-navy-50/80 p-1.5 shadow-horizon-sm md:flex">
              <div className="relative hidden lg:block">
                <Search className="pointer-events-none absolute left-3 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-navy-500" />
                <input
                  className="h-8 w-44 rounded-full border border-transparent bg-white/90 py-1.5 pl-8 pr-3 text-xs text-navy-800 outline-none transition focus:border-primary-300 focus:ring-2 focus:ring-primary-500/20"
                  placeholder="Search"
                />
              </div>
              <div className="hidden rounded-full border border-navy-200 bg-white px-3 py-1.5 text-xs font-medium text-navy-600 lg:block">
                Today: {now}
              </div>
              <button
                type="button"
                aria-label="Notifications"
                className="flex h-8 w-8 items-center justify-center rounded-full text-navy-600 transition hover:bg-white hover:text-navy-900"
              >
                <Bell className="h-4 w-4" />
              </button>
              <button
                type="button"
                aria-label="Theme toggle"
                className="flex h-8 w-8 items-center justify-center rounded-full text-navy-600 transition hover:bg-white hover:text-navy-900"
              >
                <MoonStar className="h-4 w-4" />
              </button>
              <button
                type="button"
                aria-label="Settings"
                className="flex h-8 w-8 items-center justify-center rounded-full text-navy-600 transition hover:bg-white hover:text-navy-900"
              >
                <Settings2 className="h-4 w-4" />
              </button>
              <div className="flex items-center gap-2 rounded-full border border-navy-200 bg-white px-2 py-1">
                <div className="flex h-7 w-7 items-center justify-center rounded-full bg-primary-700 text-white">
                  <CircleUserRound className="h-5 w-5" />
                </div>
                <div className="hidden pr-1 lg:block">
                  <p className="text-xs font-semibold leading-none text-navy-900">
                    {user?.full_name || user?.username || 'Admin'}
                  </p>
                  <p className="text-[10px] leading-none text-navy-600">
                    {user?.role?.name || 'Store Owner'}
                  </p>
                </div>
              </div>
              <Button
                type="button"
                aria-label="Logout"
                variant="ghost"
                size="icon"
                className="h-8 w-8"
                onClick={async () => onLogout()}
                disabled={logoutMutation.isPending}
              >
                <LogOut className="h-4 w-4" />
              </Button>
            </div>

            <div className="flex items-center gap-2 md:hidden">
              <Button aria-label="Search" variant="ghost" size="icon">
                <Search className="h-4 w-4" />
              </Button>
              <Button aria-label="Notifications" variant="ghost" size="icon">
                <Bell className="h-4 w-4" />
              </Button>
              <Button aria-label="Logout" variant="ghost" size="icon" onClick={async () => onLogout()}>
                <LogOut className="h-4 w-4" />
              </Button>
            </div>
          </header>

          <main className="mx-4 min-w-0 py-4 lg:py-5">
            <Outlet />
          </main>
        </div>
      </div>

      <div
        className={cn(
          'fixed inset-0 z-40 bg-slate-900/30 transition-opacity duration-200 lg:hidden',
          sidebarOpen ? 'opacity-100' : 'pointer-events-none opacity-0',
        )}
        onClick={closeSidebar}
      />
      <aside
        className={cn(
          'fixed inset-y-0 left-0 z-50 w-[280px] transform bg-white shadow-horizon-xl transition-transform duration-300 lg:hidden',
          sidebarOpen ? 'translate-x-0' : '-translate-x-full',
        )}
      >
        <div className="absolute right-4 top-4">
          <Button variant="ghost" size="icon" onClick={closeSidebar}>
            <span className="sr-only">Close sidebar</span>
            <X className="h-5 w-5" />
          </Button>
        </div>
        <SidebarContent onNavigate={closeSidebar} />
      </aside>
    </div>
  )
}
