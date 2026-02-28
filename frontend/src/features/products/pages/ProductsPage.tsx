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
import { useConfirmDialog } from '@/hooks/useConfirmDialog'
import { useCrudModal } from '@/hooks/useCrudModal'
import { useToast } from '@/hooks/useToast'
import { formatCurrencyVND, getApiErrorMessage } from '@/lib/utils'

const PAGE_SIZE = 10
const TYPE_CODE_REGEX = /^[A-Z][A-Z0-9_]{1,30}$/

interface ProductVariantAttributeDraft {
  id: string
  type_code: string
  value: string
}

interface ProductVariantDraft {
  id: string
  name: string
  sku: string
  barcode: string
  unit: ProductFormValues['unit']
  cost_price: number
  selling_price: number
  is_active: boolean
  attributes: ProductVariantAttributeDraft[]
}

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

function createId() {
  return `${Date.now()}-${Math.random().toString(36).slice(2, 8)}`
}

function newVariant(): ProductVariantDraft {
  return {
    id: createId(),
    name: '',
    sku: '',
    barcode: '',
    unit: 'PCS',
    cost_price: 0,
    selling_price: 0,
    is_active: true,
    attributes: [{ id: createId(), type_code: '', value: '' }],
  }
}

function validateVariantDraft(variants: ProductVariantDraft[]) {
  if (variants.length === 0) return null

  const skuSeen = new Set<string>()

  for (let i = 0; i < variants.length; i += 1) {
    const variant = variants[i]
    const variantNo = i + 1
    const sku = variant.sku.trim()
    const name = variant.name.trim()
    if (!name) return `Variant #${variantNo}: name is required.`
    if (!sku) return `Variant #${variantNo}: SKU is required.`
    if (skuSeen.has(sku)) return `Variant #${variantNo}: duplicate SKU "${sku}" in variants.`
    skuSeen.add(sku)

    if (variant.cost_price < 0 || Number.isNaN(variant.cost_price)) {
      return `Variant #${variantNo}: cost price must be >= 0.`
    }
    if (variant.selling_price < 0 || Number.isNaN(variant.selling_price)) {
      return `Variant #${variantNo}: selling price must be >= 0.`
    }

    if (variant.attributes.length === 0) {
      return `Variant #${variantNo}: at least one attribute is required.`
    }

    const typeCodeSeen = new Set<string>()
    for (let j = 0; j < variant.attributes.length; j += 1) {
      const attr = variant.attributes[j]
      const attrNo = j + 1
      const code = attr.type_code.trim().toUpperCase()
      const value = attr.value.trim()
      if (!code) return `Variant #${variantNo}, attribute #${attrNo}: type code is required.`
      if (!TYPE_CODE_REGEX.test(code)) {
        return `Variant #${variantNo}, attribute #${attrNo}: type code must match A-Z, 0-9, _.`
      }
      if (typeCodeSeen.has(code)) {
        return `Variant #${variantNo}: duplicate type code "${code}" in one variant.`
      }
      typeCodeSeen.add(code)
      if (!value) return `Variant #${variantNo}, attribute #${attrNo}: value is required.`
    }
  }

  return null
}

function buildVariantPayload(variants: ProductVariantDraft[]) {
  return variants.map((variant) => ({
    name: variant.name.trim(),
    sku: variant.sku.trim(),
    barcode: variant.barcode.trim() || undefined,
    unit: variant.unit,
    cost_price: variant.cost_price,
    selling_price: variant.selling_price,
    is_active: variant.is_active,
    attributes: Object.fromEntries(
      variant.attributes.map((attr) => [attr.type_code.trim().toUpperCase(), attr.value.trim()]),
    ),
  }))
}

export function ProductsPage() {
  const [searchParams, setSearchParams] = useSearchParams()
  const [searchInput, setSearchInput] = useState('')
  const [search, setSearch] = useState('')
  const [page, setPage] = useState(1)
  const [variants, setVariants] = useState<ProductVariantDraft[]>([])
  const [variantError, setVariantError] = useState<string | null>(null)

  const categoriesQuery = useCategories()
  const productsQuery = useProducts({ page, page_size: PAGE_SIZE, search: search || undefined })
  const createMutation = useCreateProduct()
  const updateMutation = useUpdateProduct()
  const deleteMutation = useDeleteProduct()
  const crudModal = useCrudModal<Product>()
  const confirm = useConfirmDialog()
  const toast = useToast()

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
    setVariants([])
    setVariantError(null)
    crudModal.openCreate()
  }

  function resetForm() {
    form.reset(defaultFormValues)
    setVariants([])
    setVariantError(null)
    crudModal.close()
  }

  function editProduct(product: Product) {
    crudModal.openEdit(product)
    setVariants([])
    setVariantError(null)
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
    const variantValidationError = validateVariantDraft(variants)
    if (variantValidationError) {
      setVariantError(variantValidationError)
      return
    }
    setVariantError(null)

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
      toast.success('Product updated')
    } else {
      await createMutation.mutateAsync(payload)
      toast.success('Product created')
    }

    if (variants.length > 0) {
      const variantPayload = buildVariantPayload(variants)
      localStorage.setItem('product_variants_draft_payload', JSON.stringify(variantPayload))
      toast.info('Variant draft saved for BE API integration')
    }

    resetForm()
  }

  async function removeProduct(product: Product) {
    const ok = await confirm({
      title: 'Delete product',
      description: `Delete "${product.name}"? This action cannot be undone.`,
      confirmLabel: 'Delete',
      variant: 'danger',
    })
    if (!ok) return
    await deleteMutation.mutateAsync(product.id)
    toast.success('Product deleted')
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

          <div className="space-y-3 lg:col-span-3">
            <div className="flex items-center justify-between gap-2">
              <div>
                <p className="text-sm font-semibold text-navy-900">Variant Builder (Type Code)</p>
                <p className="text-xs text-navy-600">
                  Build flexible variants using code-value attributes (e.g. SIZE/L, COLOR/RED).
                </p>
              </div>
              <Button
                type="button"
                variant="secondary"
                size="sm"
                onClick={() => {
                  setVariants((prev) => [...prev, newVariant()])
                  setVariantError(null)
                }}
              >
                <Plus className="mr-1 h-3.5 w-3.5" />
                Add Variant
              </Button>
            </div>

            {variants.length === 0 ? (
              <div className="rounded-md border border-dashed border-navy-300 bg-navy-50 p-3 text-xs text-navy-600">
                No variants added. Base product SKU flow will be used.
              </div>
            ) : (
              <div className="space-y-3">
                {variants.map((variant, index) => (
                  <div key={variant.id} className="rounded-md border border-navy-200 bg-navy-50 p-3">
                    <div className="mb-2 flex items-center justify-between gap-2">
                      <p className="text-sm font-semibold text-navy-900">Variant #{index + 1}</p>
                      <Button
                        type="button"
                        variant="danger"
                        size="sm"
                        onClick={() => {
                          setVariants((prev) => prev.filter((item) => item.id !== variant.id))
                        }}
                      >
                        <Trash2 className="mr-1 h-3.5 w-3.5" />
                        Remove
                      </Button>
                    </div>

                    <div className="grid gap-3 lg:grid-cols-3">
                      <div className="space-y-1">
                        <label className="text-xs font-medium text-navy-700">Variant Name</label>
                        <Input
                          value={variant.name}
                          onChange={(event) => {
                            const value = event.target.value
                            setVariants((prev) =>
                              prev.map((item) =>
                                item.id === variant.id ? { ...item, name: value } : item,
                              ),
                            )
                          }}
                          placeholder="S / Red"
                        />
                      </div>
                      <div className="space-y-1">
                        <label className="text-xs font-medium text-navy-700">Variant SKU</label>
                        <Input
                          value={variant.sku}
                          onChange={(event) => {
                            const value = event.target.value
                            setVariants((prev) =>
                              prev.map((item) =>
                                item.id === variant.id ? { ...item, sku: value } : item,
                              ),
                            )
                          }}
                          placeholder="PRD-APPLE-RED-L"
                        />
                      </div>
                      <div className="space-y-1">
                        <label className="text-xs font-medium text-navy-700">Barcode</label>
                        <Input
                          value={variant.barcode}
                          onChange={(event) => {
                            const value = event.target.value
                            setVariants((prev) =>
                              prev.map((item) =>
                                item.id === variant.id ? { ...item, barcode: value } : item,
                              ),
                            )
                          }}
                          placeholder="8938505972042"
                        />
                      </div>
                      <div className="space-y-1">
                        <label className="text-xs font-medium text-navy-700">Unit</label>
                        <Select
                          value={variant.unit}
                          onChange={(event) => {
                            const value = event.target.value as ProductFormValues['unit']
                            setVariants((prev) =>
                              prev.map((item) =>
                                item.id === variant.id ? { ...item, unit: value } : item,
                              ),
                            )
                          }}
                        >
                          {PRODUCT_UNITS.map((unit) => (
                            <option key={unit} value={unit}>
                              {unit}
                            </option>
                          ))}
                        </Select>
                      </div>

                      <div className="space-y-1">
                        <label className="text-xs font-medium text-navy-700">Cost Price</label>
                        <Input
                          type="number"
                          min={0}
                          step="0.01"
                          value={variant.cost_price}
                          onChange={(event) => {
                            const value = Number(event.target.value || 0)
                            setVariants((prev) =>
                              prev.map((item) =>
                                item.id === variant.id ? { ...item, cost_price: value } : item,
                              ),
                            )
                          }}
                        />
                      </div>
                      <div className="space-y-1">
                        <label className="text-xs font-medium text-navy-700">Selling Price</label>
                        <Input
                          type="number"
                          min={0}
                          step="0.01"
                          value={variant.selling_price}
                          onChange={(event) => {
                            const value = Number(event.target.value || 0)
                            setVariants((prev) =>
                              prev.map((item) =>
                                item.id === variant.id ? { ...item, selling_price: value } : item,
                              ),
                            )
                          }}
                        />
                      </div>
                      <div className="flex items-end">
                        <label className="inline-flex items-center gap-2 text-xs font-medium text-navy-700">
                          <input
                            type="checkbox"
                            className="h-4 w-4 accent-primary-500"
                            checked={variant.is_active}
                            onChange={(event) => {
                              const checked = event.target.checked
                              setVariants((prev) =>
                                prev.map((item) =>
                                  item.id === variant.id ? { ...item, is_active: checked } : item,
                                ),
                              )
                            }}
                          />
                          Active variant
                        </label>
                      </div>
                    </div>

                    <div className="mt-3 space-y-2 rounded-md border border-navy-200 bg-white p-3">
                      <div className="flex items-center justify-between gap-2">
                        <p className="text-xs font-semibold uppercase tracking-[0.08em] text-navy-600">
                          Attributes
                        </p>
                        <Button
                          type="button"
                          variant="secondary"
                          size="sm"
                          onClick={() => {
                            setVariants((prev) =>
                              prev.map((item) =>
                                item.id === variant.id
                                  ? {
                                      ...item,
                                      attributes: [
                                        ...item.attributes,
                                        { id: createId(), type_code: '', value: '' },
                                      ],
                                    }
                                  : item,
                              ),
                            )
                          }}
                        >
                          <Plus className="mr-1 h-3.5 w-3.5" />
                          Add Attribute
                        </Button>
                      </div>

                      {variant.attributes.map((attribute) => (
                        <div key={attribute.id} className="grid gap-2 sm:grid-cols-[1fr_1fr_auto]">
                          <Input
                            value={attribute.type_code}
                            placeholder="TYPE_CODE (e.g. SIZE)"
                            onChange={(event) => {
                              const value = event.target.value.toUpperCase()
                              setVariants((prev) =>
                                prev.map((item) =>
                                  item.id === variant.id
                                    ? {
                                        ...item,
                                        attributes: item.attributes.map((attr) =>
                                          attr.id === attribute.id ? { ...attr, type_code: value } : attr,
                                        ),
                                      }
                                    : item,
                                ),
                              )
                            }}
                          />
                          <Input
                            value={attribute.value}
                            placeholder="Value (e.g. L)"
                            onChange={(event) => {
                              const value = event.target.value
                              setVariants((prev) =>
                                prev.map((item) =>
                                  item.id === variant.id
                                    ? {
                                        ...item,
                                        attributes: item.attributes.map((attr) =>
                                          attr.id === attribute.id ? { ...attr, value } : attr,
                                        ),
                                      }
                                    : item,
                                ),
                              )
                            }}
                          />
                          <Button
                            type="button"
                            variant="danger"
                            size="sm"
                            onClick={() => {
                              setVariants((prev) =>
                                prev.map((item) =>
                                  item.id === variant.id
                                    ? {
                                        ...item,
                                        attributes: item.attributes.filter((attr) => attr.id !== attribute.id),
                                      }
                                    : item,
                                ),
                              )
                            }}
                            disabled={variant.attributes.length <= 1}
                          >
                            <Trash2 className="h-3.5 w-3.5" />
                          </Button>
                        </div>
                      ))}
                    </div>
                  </div>
                ))}
              </div>
            )}

            {variantError ? <p className="text-xs text-danger">{variantError}</p> : null}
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
