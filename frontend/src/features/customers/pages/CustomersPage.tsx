import { zodResolver } from '@hookform/resolvers/zod'
import { ChevronLeft, ChevronRight, Pencil, Plus, Trash2 } from 'lucide-react'
import { useState } from 'react'
import { useForm } from 'react-hook-form'

import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader } from '@/components/ui/card'
import { CrudFormDialog } from '@/components/ui/crud-form-dialog'
import { Input } from '@/components/ui/input'
import { Select } from '@/components/ui/select'
import { Skeleton } from '@/components/ui/skeleton'
import { Textarea } from '@/components/ui/textarea'
import {
  useCreateCustomer,
  useCustomers,
  useDeleteCustomer,
  useUpdateCustomer,
} from '@/features/customers/api/customers-api'
import type {
  Customer,
  CustomerCreatePayload,
  CustomerGroup,
  CustomerUpdatePayload,
} from '@/features/customers/types'
import {
  CUSTOMER_GROUPS,
  customerFormSchema,
  type CustomerFormValues,
} from '@/features/customers/validators'
import { useConfirmDialog } from '@/hooks/useConfirmDialog'
import { useCrudModal } from '@/hooks/useCrudModal'
import { useToast } from '@/hooks/useToast'
import { formatCurrencyVND, getApiErrorMessage } from '@/lib/utils'

const PAGE_SIZE = 10

const defaultFormValues: CustomerFormValues = {
  name: '',
  phone: '',
  email: '',
  address: '',
  customer_group: 'REGULAR',
  notes: '',
}

function getGroupBadgeVariant(group: CustomerGroup): 'neutral' | 'info' | 'warning' {
  if (group === 'VIP') return 'warning'
  if (group === 'WHOLESALE') return 'info'
  return 'neutral'
}

export function CustomersPage() {
  const [searchInput, setSearchInput] = useState('')
  const [search, setSearch] = useState('')
  const [groupFilter, setGroupFilter] = useState<'ALL' | CustomerGroup>('ALL')
  const [page, setPage] = useState(1)
  const crudModal = useCrudModal<Customer>()

  const customersQuery = useCustomers({
    page,
    page_size: PAGE_SIZE,
    search: search || undefined,
    customer_group: groupFilter === 'ALL' ? undefined : groupFilter,
  })
  const createMutation = useCreateCustomer()
  const updateMutation = useUpdateCustomer()
  const deleteMutation = useDeleteCustomer()
  const confirm = useConfirmDialog()
  const toast = useToast()

  const form = useForm<CustomerFormValues>({
    resolver: zodResolver(customerFormSchema),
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

  function editCustomer(customer: Customer) {
    crudModal.openEdit(customer)
    form.reset({
      name: customer.name,
      phone: customer.phone,
      email: customer.email ?? '',
      address: customer.address ?? '',
      customer_group: customer.customer_group,
      notes: customer.notes ?? '',
    })
  }

  async function submit(values: CustomerFormValues) {
    const normalized: CustomerCreatePayload = {
      name: values.name.trim(),
      phone: values.phone.trim(),
      customer_group: values.customer_group,
      email: values.email?.trim() || undefined,
      address: values.address?.trim() || undefined,
      notes: values.notes?.trim() || undefined,
    }

    if (crudModal.editingItem) {
      const updatePayload: CustomerUpdatePayload = {
        name: normalized.name,
        phone: normalized.phone,
        customer_group: normalized.customer_group,
      }
      if (normalized.email) updatePayload.email = normalized.email
      if (normalized.address) updatePayload.address = normalized.address
      if (normalized.notes) updatePayload.notes = normalized.notes

      await updateMutation.mutateAsync({
        id: crudModal.editingItem.id,
        payload: updatePayload,
      })
      toast.success('Customer updated')
    } else {
      await createMutation.mutateAsync(normalized)
      toast.success('Customer created')
    }

    resetForm()
  }

  async function removeCustomer(customer: Customer) {
    if (customer.is_guest) return
    const ok = await confirm({
      title: 'Delete customer',
      description: `Delete "${customer.name}"? This action cannot be undone.`,
      confirmLabel: 'Delete',
      variant: 'danger',
    })
    if (!ok) return
    await deleteMutation.mutateAsync(customer.id)
    toast.success('Customer deleted')
    if (crudModal.editingItem?.id === customer.id) {
      resetForm()
    }
  }

  const rows = customersQuery.data?.data ?? []
  const pagination = customersQuery.data?.pagination
  const mutationError = createMutation.error ?? updateMutation.error ?? deleteMutation.error
  const isSubmitting = createMutation.isPending || updateMutation.isPending

  return (
    <div className="space-y-4">
      <Card>
        <CardHeader className="pb-2">
          <div className="flex flex-col gap-3 xl:flex-row xl:items-center xl:justify-between">
            <div>
              <h2 className="text-2xl font-bold text-navy-900">Customers</h2>
              <p className="text-sm text-navy-600">
                Manage customer profiles, groups, and loyalty baseline data.
              </p>
            </div>

            <div className="flex w-full flex-col gap-2 xl:w-auto xl:flex-row">
              <form
                className="grid w-full gap-2 sm:grid-cols-[minmax(0,1fr)_160px_auto] xl:w-[640px]"
                onSubmit={(event) => {
                  event.preventDefault()
                  setPage(1)
                  setSearch(searchInput.trim())
                }}
              >
                <Input
                  placeholder="Search by name, phone, email..."
                  value={searchInput}
                  onChange={(event) => setSearchInput(event.target.value)}
                />
                <Select
                  value={groupFilter}
                  onChange={(event) => {
                    setPage(1)
                    setGroupFilter(event.target.value as 'ALL' | CustomerGroup)
                  }}
                >
                  <option value="ALL">All Groups</option>
                  {CUSTOMER_GROUPS.map((group) => (
                    <option key={group} value={group}>
                      {group}
                    </option>
                  ))}
                </Select>
                <Button type="submit" variant="secondary">
                  Search
                </Button>
              </form>
              <Button onClick={openCreateModal}>
                <Plus className="mr-1 h-4 w-4" />
                Add Customer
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
        title={crudModal.isEditing ? 'Edit Customer' : 'Create Customer'}
        description="Create or update customer profile and segmentation."
        submitLabel={crudModal.isEditing ? 'Update Customer' : 'Create Customer'}
        isSubmitting={isSubmitting}
        error={mutationError ? getApiErrorMessage(mutationError) : undefined}
        onSubmit={form.handleSubmit(async (values) => {
          await submit(values)
        })}
      >
        <div className="grid gap-4 lg:grid-cols-3">
          <div className="space-y-1">
            <label className="text-sm font-medium text-navy-800">Name</label>
            <Input {...form.register('name')} placeholder="Nguyen Van B" />
            {form.formState.errors.name ? (
              <p className="text-xs text-danger">{form.formState.errors.name.message}</p>
            ) : null}
          </div>

          <div className="space-y-1">
            <label className="text-sm font-medium text-navy-800">Phone</label>
            <Input {...form.register('phone')} placeholder="+84901234567" />
            {form.formState.errors.phone ? (
              <p className="text-xs text-danger">{form.formState.errors.phone.message}</p>
            ) : null}
          </div>

          <div className="space-y-1">
            <label className="text-sm font-medium text-navy-800">Customer Group</label>
            <Select {...form.register('customer_group')}>
              {CUSTOMER_GROUPS.map((group) => (
                <option key={group} value={group}>
                  {group}
                </option>
              ))}
            </Select>
            {form.formState.errors.customer_group ? (
              <p className="text-xs text-danger">{form.formState.errors.customer_group.message}</p>
            ) : null}
          </div>

          <div className="space-y-1">
            <label className="text-sm font-medium text-navy-800">Email</label>
            <Input {...form.register('email')} placeholder="customer@example.com" />
            {form.formState.errors.email ? (
              <p className="text-xs text-danger">{form.formState.errors.email.message}</p>
            ) : null}
          </div>

          <div className="space-y-1 lg:col-span-2">
            <label className="text-sm font-medium text-navy-800">Address</label>
            <Input {...form.register('address')} placeholder="123 Nguyen Trai, District 1" />
            {form.formState.errors.address ? (
              <p className="text-xs text-danger">{form.formState.errors.address.message}</p>
            ) : null}
          </div>

          <div className="space-y-1 lg:col-span-3">
            <label className="text-sm font-medium text-navy-800">Notes</label>
            <Textarea {...form.register('notes')} placeholder="Loyal customer notes..." />
            {form.formState.errors.notes ? (
              <p className="text-xs text-danger">{form.formState.errors.notes.message}</p>
            ) : null}
          </div>
        </div>
      </CrudFormDialog>

      <Card>
        <CardHeader className="pb-2">
          <h3 className="text-lg font-bold text-navy-900">Customer List</h3>
        </CardHeader>
        <CardContent className="overflow-x-auto">
          {customersQuery.isPending ? (
            <div className="space-y-2">
              {Array.from({ length: 8 }).map((_, index) => (
                <Skeleton key={index} className="h-10 w-full" />
              ))}
            </div>
          ) : customersQuery.isError ? (
            <p className="text-sm text-danger">{getApiErrorMessage(customersQuery.error)}</p>
          ) : rows.length === 0 ? (
            <p className="text-sm text-navy-600">No customers found.</p>
          ) : (
            <>
              <table className="min-w-[900px] text-sm">
                <thead>
                  <tr className="border-b border-navy-200 text-left text-xs uppercase tracking-[0.06em] text-navy-600">
                    <th className="px-3 py-2">Name</th>
                    <th className="px-3 py-2">Phone</th>
                    <th className="px-3 py-2">Group</th>
                    <th className="px-3 py-2 text-right">Loyalty</th>
                    <th className="px-3 py-2 text-right">Total Spent</th>
                    <th className="px-3 py-2">Type</th>
                    <th className="px-3 py-2 text-right">Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {rows.map((item) => (
                    <tr key={item.id} className="border-b border-navy-100">
                      <td className="px-3 py-3 text-navy-900">
                        <p>{item.name}</p>
                        <p className="text-xs text-navy-600">{item.email ?? '-'}</p>
                      </td>
                      <td className="px-3 py-3 text-navy-700">{item.phone}</td>
                      <td className="px-3 py-3">
                        <Badge variant={getGroupBadgeVariant(item.customer_group)}>{item.customer_group}</Badge>
                      </td>
                      <td className="mono px-3 py-3 text-right text-navy-700">
                        {item.loyalty_points.toLocaleString('en-US')}
                      </td>
                      <td className="mono px-3 py-3 text-right text-navy-900">
                        {formatCurrencyVND(Number(item.total_spent))}
                      </td>
                      <td className="px-3 py-3">
                        <Badge variant={item.is_guest ? 'info' : 'success'}>
                          {item.is_guest ? 'GUEST' : 'REGISTERED'}
                        </Badge>
                      </td>
                      <td className="px-3 py-3">
                        <div className="flex justify-end gap-2">
                          <Button size="sm" variant="secondary" onClick={() => editCustomer(item)}>
                            <Pencil className="mr-1 h-3.5 w-3.5" />
                            Edit
                          </Button>
                          <Button
                            size="sm"
                            variant="danger"
                            onClick={async () => removeCustomer(item)}
                            disabled={deleteMutation.isPending || item.is_guest}
                            title={item.is_guest ? 'Guest customer cannot be deleted' : 'Delete customer'}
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
