import type { InputHTMLAttributes } from 'react'

import { cn } from '@/lib/utils'

type InputProps = InputHTMLAttributes<HTMLInputElement>

export function Input({ className, ...props }: InputProps) {
  return (
    <input
      className={cn(
        'h-11 w-full rounded-md border border-navy-300 bg-white px-3 text-sm text-navy-900 outline-none transition placeholder:text-navy-500 focus:border-primary-500 focus:ring-2 focus:ring-primary-500/20 disabled:cursor-not-allowed disabled:bg-navy-100 disabled:opacity-70',
        className,
      )}
      {...props}
    />
  )
}

