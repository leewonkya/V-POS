import { z } from 'zod'

const phoneRegex = /^\+?\d{7,15}$/

export const supplierFormSchema = z.object({
  name: z.string().trim().min(1, 'Name is required').max(200, 'Name is too long'),
  contact_person: z.string().trim().max(200, 'Contact person is too long').optional().or(z.literal('')),
  phone: z.string().trim().min(1, 'Phone is required').regex(phoneRegex, 'Invalid phone format'),
  email: z.string().trim().email('Invalid email').optional().or(z.literal('')),
  tax_code: z.string().trim().max(100, 'Tax code is too long').optional().or(z.literal('')),
  is_active: z.boolean(),
})

export type SupplierFormValues = z.infer<typeof supplierFormSchema>

