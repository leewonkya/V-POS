import type { TextareaHTMLAttributes } from 'react'

import { cn } from '@/lib/utils'

type TextareaProps = TextareaHTMLAttributes<HTMLTextAreaElement>

export function Textarea({ className, ...props }: TextareaProps) {
  return (
    <textarea
      className={cn(
        'min-h-[100px] w-full rounded-md border border-navy-300 bg-white px-3 py-2 text-sm text-navy-900 outline-none transition placeholder:text-navy-500 focus:border-primary-500 focus:ring-2 focus:ring-primary-500/20 disabled:cursor-not-allowed disabled:bg-navy-100 disabled:opacity-70',
        className,
      )}
      {...props}
    />
  )
}

