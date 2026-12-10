import * as React from "react";
import { cva, type VariantProps } from "class-variance-authority";

import { cn } from "@/lib/utils";

/** Status badges. "need" uses accent-soft with accent-ink text (6.45:1); marigold is never text. */
const badgeVariants = cva(
  "inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-caption font-bold leading-normal",
  {
    variants: {
      variant: {
        done: "bg-primary-soft text-primary",
        need: "border border-accent-line bg-accent-soft text-accent-ink",
        optional: "bg-surface-2 text-muted",
        danger: "bg-danger-soft text-danger",
        outline: "border border-line-strong bg-surface text-ink",
      },
    },
    defaultVariants: { variant: "done" },
  },
);

export interface BadgeProps extends React.HTMLAttributes<HTMLSpanElement>, VariantProps<typeof badgeVariants> {}

function Badge({ className, variant, ...props }: BadgeProps) {
  return <span className={cn(badgeVariants({ variant }), className)} {...props} />;
}

export { Badge, badgeVariants };
