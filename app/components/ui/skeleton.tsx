'use client'

import { cn } from '@/lib/utils'

function Skeleton({ className, ...props }: React.HTMLAttributes<HTMLDivElement>) {
  return (
    <div
      className={cn('shimmer rounded bg-surface-elevated', className)}
      {...props}
    />
  )
}

export { Skeleton }
