import { useState } from 'react'

interface CrudModalState<TItem> {
  isOpen: boolean
  editingItem: TItem | null
  isEditing: boolean
  openCreate: () => void
  openEdit: (item: TItem) => void
  close: () => void
  setOpen: (open: boolean) => void
}

export function useCrudModal<TItem>(): CrudModalState<TItem> {
  const [isOpen, setIsOpen] = useState(false)
  const [editingItem, setEditingItem] = useState<TItem | null>(null)

  function openCreate() {
    setEditingItem(null)
    setIsOpen(true)
  }

  function openEdit(item: TItem) {
    setEditingItem(item)
    setIsOpen(true)
  }

  function close() {
    setIsOpen(false)
    setEditingItem(null)
  }

  function setOpen(open: boolean) {
    if (open) {
      setIsOpen(true)
      return
    }
    close()
  }

  return {
    isOpen,
    editingItem,
    isEditing: editingItem !== null,
    openCreate,
    openEdit,
    close,
    setOpen,
  }
}

