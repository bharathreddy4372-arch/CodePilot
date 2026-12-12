import * as React from 'react';
import { cva, type VariantProps } from 'class-variance-authority';
import { cn } from '@/lib/utils';

const badgeVariants = cva(
  'inline-flex items-center rounded-full border px-2 py-0.5 text-[10px] font-mono font-bold transition-colors',
  {
    variants: {
      variant: {
        default: 'border-cyan-500/30 bg-cyan-950 text-neonCyan',
        success: 'border-emerald-500/30 bg-emerald-950 text-neonEmerald',
        destructive: 'border-rose-500/30 bg-rose-950 text-neonRose',
        outline: 'border-borderSubtle text-slate-300',
      },
    },
    defaultVariants: { variant: 'default' },
  }
);

export interface BadgeProps extends React.HTMLAttributes<HTMLDivElement>, VariantProps<typeof badgeVariants> {}

function Badge({ className, variant, ...props }: BadgeProps) {
  return <div className={cn(badgeVariants({ variant }), className)} {...props} />;
}

export { Badge, badgeVariants };
