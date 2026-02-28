import { clsx, type ClassValue } from 'clsx'
import { twMerge } from 'tailwind-merge'

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs))
}

export function formatCurrencyVND(value: number) {
  return new Intl.NumberFormat('vi-VN', {
    style: 'currency',
    currency: 'VND',
    maximumFractionDigits: 0,
  }).format(value)
}

export function formatCompactNumber(value: number) {
  return new Intl.NumberFormat('en-US', {
    notation: 'compact',
    maximumFractionDigits: 1,
  }).format(value)
}

export function getApiErrorMessage(error: unknown, fallback = 'Request failed') {
  if (!error || typeof error !== 'object') {
    return fallback
  }

  type ErrorWithResponse = {
    response?: {
      data?: {
        detail?: string | { msg?: string }[] | { message?: string }
        message?: string
      }
    }
    message?: string
  }

  const withResponse = error as ErrorWithResponse
  const detail = withResponse.response?.data?.detail
  const message = withResponse.response?.data?.message

  if (typeof detail === 'string' && detail.trim()) {
    return detail
  }

  if (Array.isArray(detail) && detail.length > 0) {
    const firstMessage = detail.find((item) => item.msg)?.msg
    if (firstMessage) return firstMessage
  }

  if (typeof message === 'string' && message.trim()) {
    return message
  }

  if (typeof withResponse.message === 'string' && withResponse.message.trim()) {
    return withResponse.message
  }

  return fallback
}
