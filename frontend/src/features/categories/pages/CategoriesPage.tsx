import { zodResolver } from '@hookform/resolvers/zod'
import { Pencil, Plus, Trash2 } from 'lucide-react'
import { useMemo, useState } from 'react'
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
  flattenCategories,
  useCategories,
  useCreateCategory,
  useDeleteCategory,
  useUpdateCategory,
} from '@/features/categories/api/categories-api'
import type { FlatCategory } from '@/features/categories/types'
import {
  categoryFormSchema,
  type CategoryFormValues,
} from '@/features/categories/validators'
import { useConfirmDialog } from '@/hooks/useConfirmDialog'
import { useCrudModal } from '@/hooks/useCrudModal'
import { useToast } from '@/hooks/useToast'
import { getApiErrorMessage } from '@/lib/utils'

const defaultFormValues: CategoryFormValues = {
  name: '',
  description: '',
  parent_id: '',
}

export function CategoriesPage() {
  const [search, setSearch] = useState('')
  const crudModal = useCrudModal<FlatCategory>()

  const categoriesQuery = useCategories()
  const createMutation = useCreateCategory()
  const updateMutation = useUpdateCategory()
  const deleteMutation = useDeleteCategory()
  const confirm = useConfirmDialog()
  const toast = useToast()

  const form = useForm<CategoryFormValues>({
    resolver: zodResolver(categoryFormSchema),
    defaultValues: defaultFormValues,
  })

  const flatCategories = useMemo(() => {
    if (!categoriesQuery.data) return []
    return flattenCategories(categoriesQuery.data)
  }, [categoriesQuery.data])

  const parentOptions = useMemo(() => {
    if (!crudModal.editingItem) return flatCategories
    return flatCategories.filter((item) => item.id !== crudModal.editingItem?.id)
  }, [crudModal.editingItem, flatCategories])

  const visibleRows = useMemo(() => {
    const q = search.trim().toLowerCase()
    if (!q) return flatCategories
    return flatCategories.filter((item) => {
      return (
        item.name.toLowerCase().includes(q) ||
        (item.description ?? '').toLowerCase().includes(q)
      )
    })
  }, [flatCategories, search])

  const parentNameMap = useMemo(() => {
    return new Map(flatCategories.map((item) => [item.id, item.name]))
  }, [flatCategories])

  function openCreateModal() {
    form.reset(defaultFormValues)
    crudModal.openCreate()
  }

  function resetForm() {
    form.reset(defaultFormValues)
    crudModal.close()
  }

  function onEdit(category: FlatCategory) {
    crudModal.openEdit(category)
    form.reset({
      name: category.name,
      description: category.description ?? '',
      parent_id: category.parent_id ?? '',
    })
  }

  async function onDelete(id: string, name: string) {
    const ok = await confirm({
      title: 'Delete category',
      description: `Delete "${name}"? Products in this category will be unlinked.`,
      confirmLabel: 'Delete',
      variant: 'danger',
    })
    if (!ok) return
    await deleteMutation.mutateAsync(id)
    toast.success('Category deleted')
    if (crudModal.editingItem?.id === id) {
      resetForm()
    }
  }

  async function onSubmit(values: CategoryFormValues) {
    const payload = {
      name: values.name.trim(),
      description: values.description?.trim() || undefined,
      parent_id: values.parent_id || undefined,
    }

    if (crudModal.editingItem) {
      await updateMutation.mutateAsync({
        id: crudModal.editingItem.id,
        payload: {
          ...payload,
          parent_id: values.parent_id ? values.parent_id : null,
        },
      })
      toast.success('Category updated')
    } else {
      await createMutation.mutateAsync(payload)
      toast.success('Category created')
    }

    resetForm()
  }

  const mutationError = createMutation.error ?? updateMutation.error ?? deleteMutation.error
  const isSubmitting = createMutation.isPending || updateMutation.isPending

  return (
    <div className="space-y-4">
      <Card>
        <CardHeader className="pb-2">
          <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
            <div>
              <h2 className="text-2xl font-bold text-navy-900">Categories</h2>
              <p className="text-sm text-navy-600">
                Manage category tree used by products and filters.
              </p>
            </div>
            <div className="flex w-full flex-col gap-2 sm:w-auto sm:flex-row">
              <div className="w-full sm:w-[320px]">
                <Input
                  placeholder="Search categories..."
                  value={search}
                  onChange={(event) => setSearch(event.target.value)}
                />
              </div>
              <Button onClick={openCreateModal}>
                <Plus className="mr-1 h-4 w-4" />
                Add Category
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
        title={crudModal.isEditing ? 'Edit Category' : 'Create Category'}
        description="Create or update category nodes used by product grouping."
        submitLabel={crudModal.isEditing ? 'Update Category' : 'Create Category'}
        isSubmitting={isSubmitting}
        error={mutationError ? getApiErrorMessage(mutationError) : undefined}
        onSubmit={form.handleSubmit(async (values) => {
          await onSubmit(values)
        })}
      >
        <div className="grid gap-4 lg:grid-cols-2">
          <div className="space-y-1">
            <label className="text-sm font-medium text-navy-800">Name</label>
            <Input placeholder="Fruits" {...form.register('name')} />
            {form.formState.errors.name ? (
              <p className="text-xs text-danger">{form.formState.errors.name.message}</p>
            ) : null}
          </div>

          <div className="space-y-1">
            <label className="text-sm font-medium text-navy-800">Parent Category</label>
            <Select {...form.register('parent_id')}>
              <option value="">No parent (root)</option>
              {parentOptions.map((item) => (
                <option key={item.id} value={item.id}>
                  {'-'.repeat(item.depth)} {item.name}
                </option>
              ))}
            </Select>
            {form.formState.errors.parent_id ? (
              <p className="text-xs text-danger">{form.formState.errors.parent_id.message}</p>
            ) : null}
          </div>

          <div className="space-y-1 lg:col-span-2">
            <label className="text-sm font-medium text-navy-800">Description</label>
            <Textarea placeholder="Category description..." {...form.register('description')} />
            {form.formState.errors.description ? (
              <p className="text-xs text-danger">{form.formState.errors.description.message}</p>
            ) : null}
          </div>
        </div>
      </CrudFormDialog>

      <Card>
        <CardHeader className="pb-2">
          <h3 className="text-lg font-bold text-navy-900">Category List</h3>
        </CardHeader>
        <CardContent className="overflow-x-auto">
          {categoriesQuery.isPending ? (
            <div className="space-y-2">
              {Array.from({ length: 5 }).map((_, index) => (
                <Skeleton key={index} className="h-10 w-full" />
              ))}
            </div>
          ) : categoriesQuery.isError ? (
            <p className="text-sm text-danger">{getApiErrorMessage(categoriesQuery.error)}</p>
          ) : visibleRows.length === 0 ? (
            <p className="text-sm text-navy-600">No categories found.</p>
          ) : (
            <table className="min-w-full text-sm">
              <thead>
                <tr className="border-b border-navy-200 text-left text-xs uppercase tracking-[0.06em] text-navy-600">
                  <th className="px-3 py-2">Name</th>
                  <th className="px-3 py-2">Parent</th>
                  <th className="px-3 py-2">Description</th>
                  <th className="px-3 py-2 text-right">Actions</th>
                </tr>
              </thead>
              <tbody>
                {visibleRows.map((item) => (
                  <tr key={item.id} className="border-b border-navy-100">
                    <td className="px-3 py-3 text-navy-900">
                      <span style={{ paddingLeft: `${item.depth * 12}px` }}>{item.name}</span>
                    </td>
                    <td className="px-3 py-3 text-navy-600">
                      {item.parent_id ? (
                        <Badge variant="neutral">{parentNameMap.get(item.parent_id) ?? 'Unknown'}</Badge>
                      ) : (
                        <Badge variant="info">Root</Badge>
                      )}
                    </td>
                    <td className="px-3 py-3 text-navy-600">{item.description ?? '-'}</td>
                    <td className="px-3 py-3">
                      <div className="flex justify-end gap-2">
                        <Button variant="secondary" size="sm" onClick={() => onEdit(item)}>
                          <Pencil className="mr-1 h-3.5 w-3.5" />
                          Edit
                        </Button>
                        <Button
                          variant="danger"
                          size="sm"
                          onClick={async () => onDelete(item.id, item.name)}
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
          )}
        </CardContent>
      </Card>
    </div>
  )
}
