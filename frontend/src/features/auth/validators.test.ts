import { describe, expect, it } from 'vitest'

import { loginFormSchema } from '@/features/auth/validators'

describe('loginFormSchema', () => {
  it('accepts valid username and password', () => {
    const parsed = loginFormSchema.safeParse({
      username: 'admin',
      password: 'secret123',
    })

    expect(parsed.success).toBe(true)
  })

  it('rejects empty username', () => {
    const parsed = loginFormSchema.safeParse({
      username: '',
      password: 'secret123',
    })

    expect(parsed.success).toBe(false)
  })
})

