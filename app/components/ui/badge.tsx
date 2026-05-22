'use client'

import * as React from 'react'
import { cva, type VariantProps } from 'class-variance-authority'
import { cn } from '@/lib/utils'

const badgeVariants = cva(
  'inline-flex items-center rounded px-2 py-0.5 text-xs font-subheading font-semibold uppercase tracking-wide transition-colors',
  {
    variants: {
      variant: {
        default: 'bg-primary/20 text-primary border border-primary/30',
        secondary: 'bg-surface-elevated text-text-secondary border border-border',
        gold: 'bg-accent/20 text-accent border border-accent/30',
        success: 'bg-success/20 text-success border border-success/30',
        warning: 'bg-warning/20 text-warning border border-warning/30',
        danger: 'bg-error/20 text-error border border-error/30',
        football: 'bg-football-bg text-football-text border border-football-border',
        basketball: 'bg-basketball-bg text-basketball-text border border-basketball-border',
        baseball: 'bg-baseball-bg text-baseball-text border border-baseball-border',
        outline: 'border border-border text-text-primary bg-transparent',
        priority: 'bg-red-500/20 text-red-400 border border-red-500/30',
        monitor: 'bg-yellow-500/20 text-yellow-400 border border-yellow-500/30',
        pass: 'bg-surface-elevated text-text-muted border border-border',
      },
    },
    defaultVariants: {
      variant: 'default',
    },
  }
)

export interface BadgeProps
  extends React.HTMLAttributes<HTMLDivElement>,
    VariantProps<typeof badgeVariants> {}

function Badge({ className, variant, ...props }: BadgeProps) {
  return (
    <div className={cn(badgeVariants({ variant }), className)} {...props} />
  )
}

export { Badge, badgeVariants }
