import { zodResolver } from '@hookform/resolvers/zod'
import { ChevronLeft, ChevronRight, Pencil, Plus, Trash2 } from 'lucide-react'
import { useState } from 'react'
import { useForm } from 'react-hook-form'

import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader } from '@/components/ui/card'
import { CrudFormDialog } from '@/components/ui/crud-form-dialog'
import { Input } from '@/components/ui/input'
import { Skeleton } from '@/components/ui/skeleton'
import {
  useCreateSupplier,
  useDeleteSupplier,
  useSuppliers,
  useUpdateSupplier,
} from '@/features/suppliers/api/suppliers-api'
import type { Supplier } from '@/features/suppliers/types'
import {
  supplierFormSchema,
  type SupplierFormValues,
} from '@/features/suppliers/validators'
import { useConfirmDialog } from '@/hooks/useConfirmDialog'
import { useCrudModal } from '@/hooks/useCrudModal'
import { useToast } from '@/hooks/useToast'
import { getApiErrorMessage } from '@/lib/utils'

const PAGE_SIZE = 10

const defaultFormValues: SupplierFormValues = {
  name: '',
  contact_person: '',
  phone: '',
  email: '',
  tax_code: '',
  is_active: true,
}

export function SuppliersPage() {
  const [searchInput, setSearchInput] = useState('')
  const [search, setSearch] = useState('')
  const [page, setPage] = useState(1)
  const crudModal = useCrudModal<Supplier>()

  const suppliersQuery = useSuppliers({ page, page_size: PAGE_SIZE, search: search || undefined })
  const createMutation = useCreateSupplier()
  const updateMutation = useUpdateSupplier()
  const deleteMutation = useDeleteSupplier()
  const confirm = useConfirmDialog()
  const toast = useToast()

  const form = useForm<SupplierFormValues>({
    resolver: zodResolver(supplierFormSchema),
    defaultValues: defaultFormValues,
  })

  function openCreateModal() {
    form.reset(defaultFormValues)
    crudModal.openCreate()
  }

  function resetForm() {
    form.reset(defaultFormValues)
    crudModal.close()
  }

  function editSupplier(supplier: Supplier) {
    crudModal.openEdit(supplier)
    form.reset({
      name: supplier.name,
      contact_person: supplier.contact_person ?? '',
      phone: supplier.phone,
      email: supplier.email ?? '',
      tax_code: supplier.tax_code ?? '',
      is_active: supplier.is_active,
    })
  }

  async function submit(values: SupplierFormValues) {
    const payload = {
      name: values.name.trim(),
      contact_person: values.contact_person?.trim() || undefined,
      phone: values.phone.trim(),
      email: values.email?.trim() || undefined,
      tax_code: values.tax_code?.trim() || undefined,
      is_active: values.is_active,
    }

    if (crudModal.editingItem) {
      await updateMutation.mutateAsync({
        id: crudModal.editingItem.id,
        payload: {
          ...payload,
          tax_code: values.tax_code ? values.tax_code : null,
        },
      })
      toast.success('Supplier updated')
    } else {
      await createMutation.mutateAsync(payload)
      toast.success('Supplier created')
    }

    resetForm()
  }

  async function removeSupplier(supplier: Supplier) {
    const ok = await confirm({
      title: 'Delete supplier',
      description: `Delete "${supplier.name}"? This action cannot be undone.`,
      confirmLabel: 'Delete',
      variant: 'danger',
    })
    if (!ok) return
    await deleteMutation.mutateAsync(supplier.id)
    toast.success('Supplier deleted')
    if (crudModal.editingItem?.id === supplier.id) {
      resetForm()
    }
  }

  const rows = suppliersQuery.data?.data ?? []
  const pagination = suppliersQuery.data?.pagination
  const mutationError = createMutation.error ?? updateMutation.error ?? deleteMutation.error
  const isSubmitting = createMutation.isPending || updateMutation.isPending

  return (
    <div className="space-y-4">
      <Card>
        <CardHeader className="pb-2">
          <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
            <div>
              <h2 className="text-2xl font-bold text-navy-900">Suppliers</h2>
              <p className="text-sm text-navy-600">Manage supplier profiles and contacts.</p>
            </div>
            <div className="flex w-full flex-col gap-2 sm:w-auto sm:flex-row">
              <form
                className="flex w-full gap-2 sm:w-[320px]"
                onSubmit={(event) => {
                  event.preventDefault()
                  setPage(1)
                  setSearch(searchInput.trim())
                }}
              >
                <Input
                  placeholder="Search suppliers..."
                  value={searchInput}
                  onChange={(event) => setSearchInput(event.target.value)}
                />
                <Button type="submit" variant="secondary">
                  Search
                </Button>
              </form>
              <Button onClick={openCreateModal}>
                <Plus className="mr-1 h-4 w-4" />
                Add Supplier
              </Button>
            </div>
          </div>
        </CardHeader>
      </Card>

      <CrudFormDialog
        open={crudModal.isOpen}
        onOpenChange={(open) => {
          if (!open) resetForm()
        }}
        title={crudModal.isEditing ? 'Edit Supplier' : 'Create Supplier'}
        description="Create or update supplier contacts for purchasing."
        submitLabel={crudModal.isEditing ? 'Update Supplier' : 'Create Supplier'}
        isSubmitting={isSubmitting}
        error={mutationError ? getApiErrorMessage(mutationError) : undefined}
        onSubmit={form.handleSubmit(async (values) => {
          await submit(values)
        })}
      >
        <div className="grid gap-4 lg:grid-cols-3">
          <div className="space-y-1">
            <label className="text-sm font-medium text-navy-800">Name</label>
            <Input {...form.register('name')} placeholder="Green Farm Supplier" />
            {form.formState.errors.name ? (
              <p className="text-xs text-danger">{form.formState.errors.name.message}</p>
            ) : null}
          </div>
          <div className="space-y-1">
            <label className="text-sm font-medium text-navy-800">Contact Person</label>
            <Input {...form.register('contact_person')} placeholder="Nguyen Van A" />
          </div>
          <div className="space-y-1">
            <label className="text-sm font-medium text-navy-800">Phone</label>
            <Input {...form.register('phone')} placeholder="+84901234567" />
            {form.formState.errors.phone ? (
              <p className="text-xs text-danger">{form.formState.errors.phone.message}</p>
            ) : null}
          </div>
          <div className="space-y-1">
            <label className="text-sm font-medium text-navy-800">Email</label>
            <Input {...form.register('email')} placeholder="supplier@example.com" />
            {form.formState.errors.email ? (
              <p className="text-xs text-danger">{form.formState.errors.email.message}</p>
            ) : null}
          </div>
          <div className="space-y-1">
            <label className="text-sm font-medium text-navy-800">Tax Code</label>
            <Input {...form.register('tax_code')} placeholder="0101234567" />
          </div>
          <div className="flex items-end">
            <label className="inline-flex items-center gap-2 text-sm text-navy-800">
              <input type="checkbox" className="h-4 w-4 accent-primary-500" {...form.register('is_active')} />
              Active supplier
            </label>
          </div>
        </div>
      </CrudFormDialog>

      <Card>
        <CardHeader className="pb-2">
          <h3 className="text-lg font-bold text-navy-900">Supplier List</h3>
        </CardHeader>
        <CardContent className="overflow-x-auto">
          {suppliersQuery.isPending ? (
            <div className="space-y-2">
              {Array.from({ length: 8 }).map((_, index) => (
                <Skeleton key={index} className="h-10 w-full" />
              ))}
            </div>
          ) : suppliersQuery.isError ? (
            <p className="text-sm text-danger">{getApiErrorMessage(suppliersQuery.error)}</p>
          ) : rows.length === 0 ? (
            <p className="text-sm text-navy-600">No suppliers found.</p>
          ) : (
            <>
              <table className="min-w-full text-sm">
                <thead>
                  <tr className="border-b border-navy-200 text-left text-xs uppercase tracking-[0.06em] text-navy-600">
                    <th className="px-3 py-2">Name</th>
                    <th className="px-3 py-2">Contact</th>
                    <th className="px-3 py-2">Phone</th>
                    <th className="px-3 py-2">Products</th>
                    <th className="px-3 py-2">Status</th>
                    <th className="px-3 py-2 text-right">Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {rows.map((item) => (
                    <tr key={item.id} className="border-b border-navy-100">
                      <td className="px-3 py-3 text-navy-900">{item.name}</td>
                      <td className="px-3 py-3 text-navy-600">{item.contact_person ?? '-'}</td>
                      <td className="px-3 py-3 text-navy-700">{item.phone}</td>
                      <td className="px-3 py-3 text-navy-700">{item.product_count}</td>
                      <td className="px-3 py-3">
                        <Badge variant={item.is_active ? 'success' : 'danger'}>
                          {item.is_active ? 'ACTIVE' : 'INACTIVE'}
                        </Badge>
                      </td>
                      <td className="px-3 py-3">
                        <div className="flex justify-end gap-2">
                          <Button size="sm" variant="secondary" onClick={() => editSupplier(item)}>
                            <Pencil className="mr-1 h-3.5 w-3.5" />
                            Edit
                          </Button>
                          <Button
                            size="sm"
                            variant="danger"
                            onClick={async () => removeSupplier(item)}
                            disabled={deleteMutation.isPending}
                          >
                            <Trash2 className="mr-1 h-3.5 w-3.5" />
                            Delete
                          </Button>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>

              {pagination ? (
                <div className="mt-4 flex items-center justify-between border-t border-navy-200 pt-3 text-xs text-navy-600">
                  <p>
                    Showing page {pagination.page} of {pagination.total_pages} ({pagination.total} items)
                  </p>
                  <div className="flex items-center gap-2">
                    <Button
                      size="sm"
                      variant="secondary"
                      onClick={() => setPage((prev) => Math.max(1, prev - 1))}
                      disabled={pagination.page <= 1}
                    >
                      <ChevronLeft className="h-3.5 w-3.5" />
                    </Button>
                    <Button
                      size="sm"
                      variant="secondary"
                      onClick={() => setPage((prev) => prev + 1)}
                      disabled={pagination.page >= pagination.total_pages}
                    >
                      <ChevronRight className="h-3.5 w-3.5" />
                    </Button>
                  </div>
                </div>
              ) : null}
            </>
          )}
        </CardContent>
      </Card>
    </div>
  )
}
