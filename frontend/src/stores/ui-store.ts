import { create } from 'zustand'

export type DashboardRange = '7d' | '30d' | '90d'

interface UiState {
  sidebarOpen: boolean
  dashboardRange: DashboardRange
  toggleSidebar: () => void
  closeSidebar: () => void
  setDashboardRange: (range: DashboardRange) => void
}

export const useUiStore = create<UiState>((set) => ({
  sidebarOpen: false,
  dashboardRange: '30d',
  toggleSidebar: () => set((state) => ({ sidebarOpen: !state.sidebarOpen })),
  closeSidebar: () => set({ sidebarOpen: false }),
  setDashboardRange: (range) => set({ dashboardRange: range }),
}))

