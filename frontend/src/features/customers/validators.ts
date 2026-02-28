import { z } from 'zod'

const phoneRegex = /^\+?\d{7,15}$/

export const CUSTOMER_GROUPS = ['REGULAR', 'VIP', 'WHOLESALE'] as const

export const customerFormSchema = z.object({
  name: z.string().trim().min(1, 'Name is required').max(200, 'Name is too long'),
  phone: z.string().trim().min(1, 'Phone is required').regex(phoneRegex, 'Invalid phone format'),
  email: z.string().trim().email('Invalid email').optional().or(z.literal('')),
  address: z.string().trim().max(500, 'Address is too long').optional().or(z.literal('')),
  customer_group: z.enum(CUSTOMER_GROUPS),
  notes: z.string().trim().max(1000, 'Notes are too long').optional().or(z.literal('')),
})

export type CustomerFormValues = z.infer<typeof customerFormSchema>

