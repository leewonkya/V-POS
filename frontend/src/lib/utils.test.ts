import { describe, expect, it } from 'vitest'

import { getApiErrorMessage } from '@/lib/utils'

describe('getApiErrorMessage', () => {
  it('returns detail string when available', () => {
    const error = {
      response: {
        data: {
          detail: 'Invalid credentials',
        },
      },
    }

    expect(getApiErrorMessage(error)).toBe('Invalid credentials')
  })

  it('returns first detail array message when available', () => {
    const error = {
      response: {
        data: {
          detail: [{ msg: 'Name is required' }],
        },
      },
    }

    expect(getApiErrorMessage(error)).toBe('Name is required')
  })

  it('returns fallback for unknown object', () => {
    expect(getApiErrorMessage({}, 'Fallback message')).toBe('Fallback message')
  })
})

