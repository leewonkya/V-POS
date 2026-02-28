import { zodResolver } from '@hookform/resolvers/zod'
import { ChevronLeft, ChevronRight, Pencil, Plus, Trash2 } from 'lucide-react'
import { useEffect, useMemo, useState } from 'react'
import { useForm } from 'react-hook-form'
import { useSearchParams } from 'react-router-dom'

import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader } from '@/components/ui/card'
import { CrudFormDialog } from '@/components/ui/crud-form-dialog'
import { Input } from '@/components/ui/input'
import { Select } from '@/components/ui/select'
import { Skeleton } from '@/components/ui/skeleton'
import { Textarea } from '@/components/ui/textarea'
import { flattenCategories, useCategories } from '@/features/categories/api/categories-api'
import {
  useCreateProduct,
  useDeleteProduct,
  useProducts,
  useUpdateProduct,
} from '@/features/products/api/products-api'
import type { Product } from '@/features/products/types'
import {
  PRODUCT_UNITS,
  productFormSchema,
  type ProductFormValues,
} from '@/features/products/validators'
import { useCrudModal } from '@/hooks/useCrudModal'
import { formatCurrencyVND, getApiErrorMessage } from '@/lib/utils'

const PAGE_SIZE = 10

const defaultFormValues: ProductFormValues = {
  name: '',
  sku: '',
  barcode: '',
  description: '',
  category_id: '',
  cost_price: 0,
  selling_price: 0,
  image_url: '',
  unit: 'PCS',
  is_active: true,
}

export function ProductsPage() {
  const [searchParams, setSearchParams] = useSearchParams()
  const [searchInput, setSearchInput] = useState('')
  const [search, setSearch] = useState('')
  const [page, setPage] = useState(1)

  const categoriesQuery = useCategories()
  const productsQuery = useProducts({ page, page_size: PAGE_SIZE, search: search || undefined })
  const createMutation = useCreateProduct()
  const updateMutation = useUpdateProduct()
  const deleteMutation = useDeleteProduct()
  const crudModal = useCrudModal<Product>()

  const flatCategories = useMemo(() => {
    if (!categoriesQuery.data) return []
    return flattenCategories(categoriesQuery.data)
  }, [categoriesQuery.data])

  const form = useForm<ProductFormValues>({
    resolver: zodResolver(productFormSchema),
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

  function editProduct(product: Product) {
    crudModal.openEdit(product)
    form.reset({
      name: product.name,
      sku: product.sku,
      barcode: product.barcode ?? '',
      description: product.description ?? '',
      category_id: product.category_id ?? '',
      cost_price: Number(product.cost_price),
      selling_price: Number(product.selling_price),
      image_url: product.image_url ?? '',
      unit: product.unit,
      is_active: product.is_active,
    })
  }

  useEffect(() => {
    if (searchParams.get('create') !== '1') return

    form.reset(defaultFormValues)
    crudModal.openCreate()

    const next = new URLSearchParams(searchParams)
    next.delete('create')
    setSearchParams(next, { replace: true })
  }, [crudModal, form, searchParams, setSearchParams])

  async function submit(values: ProductFormValues) {
    const payload = {
      name: values.name.trim(),
      sku: values.sku?.trim() || undefined,
      barcode: values.barcode?.trim() || undefined,
      description: values.description?.trim() || undefined,
      category_id: values.category_id || undefined,
      cost_price: values.cost_price,
      selling_price: values.selling_price,
      image_url: values.image_url?.trim() || undefined,
      unit: values.unit,
      is_active: values.is_active,
    }

    if (crudModal.editingItem) {
      await updateMutation.mutateAsync({
        id: crudModal.editingItem.id,
        payload: {
          ...payload,
          category_id: values.category_id ? values.category_id : null,
        },
      })
    } else {
      await createMutation.mutateAsync(payload)
    }

    resetForm()
  }

  async function removeProduct(product: Product) {
    if (!window.confirm(`Delete product "${product.name}"?`)) return
    await deleteMutation.mutateAsync(product.id)
    if (crudModal.editingItem?.id === product.id) {
      resetForm()
    }
  }

  const rows = productsQuery.data?.data ?? []
  const pagination = productsQuery.data?.pagination
  const mutationError = createMutation.error ?? updateMutation.error ?? deleteMutation.error
  const isSubmitting = createMutation.isPending || updateMutation.isPending

  return (
    <div className="space-y-4">
      <Card>
        <CardHeader className="pb-2">
          <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
            <div>
              <h2 className="text-2xl font-bold text-navy-900">Products</h2>
              <p className="text-sm text-navy-600">
                Manage catalog items, pricing, and category links.
              </p>
            </div>
            <div className="flex w-full flex-col gap-2 sm:w-auto sm:flex-row">
              <form
                className="flex w-full gap-2 sm:w-[360px]"
                onSubmit={(event) => {
                  event.preventDefault()
                  setPage(1)
                  setSearch(searchInput.trim())
                }}
              >
                <Input
                  placeholder="Search by name, SKU, barcode..."
                  value={searchInput}
                  onChange={(event) => setSearchInput(event.target.value)}
                />
                <Button type="submit" variant="secondary">
                  Search
                </Button>
              </form>
              <Button onClick={openCreateModal}>
                <Plus className="mr-1 h-4 w-4" />
                Add Product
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
        title={crudModal.isEditing ? 'Edit Product' : 'Create Product'}
        description="Create or update product catalog records."
        submitLabel={crudModal.isEditing ? 'Update Product' : 'Create Product'}
        isSubmitting={isSubmitting}
        error={mutationError ? getApiErrorMessage(mutationError) : undefined}
        onSubmit={form.handleSubmit(async (values) => {
          await submit(values)
        })}
        size="xl"
      >
        <div className="grid gap-4 lg:grid-cols-3">
          <div className="space-y-1">
            <label className="text-sm font-medium text-navy-800">Name</label>
            <Input {...form.register('name')} placeholder="Mango Box" />
            {form.formState.errors.name ? (
              <p className="text-xs text-danger">{form.formState.errors.name.message}</p>
            ) : null}
          </div>
          <div className="space-y-1">
            <label className="text-sm font-medium text-navy-800">SKU (optional)</label>
            <Input {...form.register('sku')} placeholder="PRD-000001" />
          </div>
          <div className="space-y-1">
            <label className="text-sm font-medium text-navy-800">Barcode</label>
            <Input {...form.register('barcode')} placeholder="8938505972042" />
          </div>

          <div className="space-y-1">
            <label className="text-sm font-medium text-navy-800">Category</label>
            <Select {...form.register('category_id')}>
              <option value="">No category</option>
              {flatCategories.map((item) => (
                <option key={item.id} value={item.id}>
                  {'-'.repeat(item.depth)} {item.name}
                </option>
              ))}
            </Select>
            {form.formState.errors.category_id ? (
              <p className="text-xs text-danger">{form.formState.errors.category_id.message}</p>
            ) : null}
          </div>
          <div className="space-y-1">
            <label className="text-sm font-medium text-navy-800">Cost Price</label>
            <Input
              type="number"
              min={0}
              step="0.01"
              {...form.register('cost_price', { valueAsNumber: true })}
            />
            {form.formState.errors.cost_price ? (
              <p className="text-xs text-danger">{form.formState.errors.cost_price.message}</p>
            ) : null}
          </div>
          <div className="space-y-1">
            <label className="text-sm font-medium text-navy-800">Selling Price</label>
            <Input
              type="number"
              min={0}
              step="0.01"
              {...form.register('selling_price', { valueAsNumber: true })}
            />
            {form.formState.errors.selling_price ? (
              <p className="text-xs text-danger">{form.formState.errors.selling_price.message}</p>
            ) : null}
          </div>

          <div className="space-y-1">
            <label className="text-sm font-medium text-navy-800">Unit</label>
            <Select {...form.register('unit')}>
              {PRODUCT_UNITS.map((unit) => (
                <option key={unit} value={unit}>
                  {unit}
                </option>
              ))}
            </Select>
          </div>
          <div className="space-y-1 lg:col-span-2">
            <label className="text-sm font-medium text-navy-800">Image URL</label>
            <Input {...form.register('image_url')} placeholder="https://..." />
            {form.formState.errors.image_url ? (
              <p className="text-xs text-danger">{form.formState.errors.image_url.message}</p>
            ) : null}
          </div>

          <div className="space-y-1 lg:col-span-3">
            <label className="text-sm font-medium text-navy-800">Description</label>
            <Textarea {...form.register('description')} placeholder="Product notes..." />
          </div>

          <div className="lg:col-span-3">
            <label className="inline-flex items-center gap-2 text-sm text-navy-800">
              <input type="checkbox" className="h-4 w-4 accent-primary-500" {...form.register('is_active')} />
              Active product
            </label>
          </div>
        </div>
      </CrudFormDialog>

      <Card>
        <CardHeader className="pb-2">
          <h3 className="text-lg font-bold text-navy-900">Product List</h3>
        </CardHeader>
        <CardContent className="overflow-x-auto">
          {productsQuery.isPending ? (
            <div className="space-y-2">
              {Array.from({ length: 8 }).map((_, index) => (
                <Skeleton key={index} className="h-10 w-full" />
              ))}
            </div>
          ) : productsQuery.isError ? (
            <p className="text-sm text-danger">{getApiErrorMessage(productsQuery.error)}</p>
          ) : rows.length === 0 ? (
            <p className="text-sm text-navy-600">No products found.</p>
          ) : (
            <>
              <table className="min-w-full text-sm">
                <thead>
                  <tr className="border-b border-navy-200 text-left text-xs uppercase tracking-[0.06em] text-navy-600">
                    <th className="px-3 py-2">Name</th>
                    <th className="px-3 py-2">SKU</th>
                    <th className="px-3 py-2">Category</th>
                    <th className="px-3 py-2 text-right">Selling</th>
                    <th className="px-3 py-2">Status</th>
                    <th className="px-3 py-2 text-right">Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {rows.map((item) => (
                    <tr key={item.id} className="border-b border-navy-100">
                      <td className="px-3 py-3 text-navy-900">{item.name}</td>
                      <td className="mono px-3 py-3 text-navy-700">{item.sku}</td>
                      <td className="px-3 py-3 text-navy-600">{item.category?.name ?? '-'}</td>
                      <td className="px-3 py-3 text-right text-navy-900">
                        {formatCurrencyVND(Number(item.selling_price))}
                      </td>
                      <td className="px-3 py-3">
                        <Badge variant={item.is_active ? 'success' : 'danger'}>
                          {item.is_active ? 'ACTIVE' : 'INACTIVE'}
                        </Badge>
                      </td>
                      <td className="px-3 py-3">
                        <div className="flex justify-end gap-2">
                          <Button size="sm" variant="secondary" onClick={() => editProduct(item)}>
                            <Pencil className="mr-1 h-3.5 w-3.5" />
                            Edit
                          </Button>
                          <Button
                            size="sm"
                            variant="danger"
                            onClick={async () => removeProduct(item)}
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
