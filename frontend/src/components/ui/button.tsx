import { cva, type VariantProps } from 'class-variance-authority'
import type { ButtonHTMLAttributes } from 'react'

import { cn } from '@/lib/utils'

const buttonVariants = cva(
  'inline-flex items-center justify-center whitespace-nowrap rounded-md text-sm font-semibold transition-all duration-200 active:scale-[0.98] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary-500/50 disabled:pointer-events-none disabled:opacity-50',
  {
    variants: {
      variant: {
        primary: 'bg-primary-500 text-white shadow-horizon-sm hover:bg-primary-600',
        secondary: 'border border-navy-300 bg-white text-navy-800 hover:bg-navy-50',
        ghost: 'text-navy-700 hover:bg-navy-100 hover:text-navy-900',
        gold: 'bg-secondary-500 text-secondary-900 shadow-horizon-sm hover:bg-secondary-600',
        danger: 'bg-danger text-white shadow-horizon-sm hover:opacity-90',
      },
      size: {
        default: 'h-11 px-4',
        sm: 'h-10 px-3 text-xs',
        lg: 'h-14 px-6 text-base',
        icon: 'h-11 w-11',
      },
    },
    defaultVariants: {
      variant: 'primary',
      size: 'default',
    },
  },
)

type ButtonProps = ButtonHTMLAttributes<HTMLButtonElement> &
  VariantProps<typeof buttonVariants>

export function Button({ className, variant, size, type = 'button', ...props }: ButtonProps) {
  return (
    <button className={cn(buttonVariants({ variant, size }), className)} type={type} {...props} />
  )
}
