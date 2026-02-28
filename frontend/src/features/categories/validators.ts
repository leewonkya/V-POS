import { z } from 'zod'

export const categoryFormSchema = z.object({
  name: z.string().trim().min(1, 'Name is required').max(120, 'Name is too long'),
  description: z.string().trim().max(500, 'Description is too long').optional().or(z.literal('')),
  parent_id: z.string().uuid('Parent category is invalid').optional().or(z.literal('')),
})

export type CategoryFormValues = z.infer<typeof categoryFormSchema>

