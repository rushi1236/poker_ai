// frontend/store/useStore.ts
import { create } from 'zustand'

type User = { id?: string; email?: string; chips?: number }

type Store = {
  user: User | null
  setUser: (u: User | null) => void
  tableId: string | null
  setTableId: (id: string | null) => void
  seat: number
  setSeat: (s: number) => void
}

export const useStore = create<Store>((set) => ({
  user: null,
  setUser: (u) => set({ user: u }),
  tableId: null,
  setTableId: (id) => set({ tableId: id }),
  seat: 0,
  setSeat: (s) => set({ seat: s })
}))
