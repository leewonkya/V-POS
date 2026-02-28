import { z } from 'zod'

const productUnitValues = ['PCS', 'KG', 'BOX', 'LITER', 'METER', 'PACK', 'DOZEN', 'SET'] as const

export const productFormSchema = z
  .object({
    name: z.string().trim().min(1, 'Name is required').max(200, 'Name is too long'),
    sku: z.string().trim().max(60, 'SKU is too long').optional().or(z.literal('')),
    barcode: z.string().trim().max(120, 'Barcode is too long').optional().or(z.literal('')),
    description: z.string().trim().max(1000, 'Description is too long').optional().or(z.literal('')),
    category_id: z.string().uuid('Category is invalid').optional().or(z.literal('')),
    cost_price: z.number().min(0, 'Cost price must be >= 0'),
    selling_price: z.number().min(0, 'Selling price must be >= 0'),
    image_url: z.string().trim().url('Image URL is invalid').optional().or(z.literal('')),
    unit: z.enum(productUnitValues),
    is_active: z.boolean(),
  })

export type ProductFormValues = z.infer<typeof productFormSchema>
export const PRODUCT_UNITS = productUnitValues
