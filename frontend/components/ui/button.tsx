import * as React from "react";
import { Slot } from "@radix-ui/react-slot";
import { cva, type VariantProps } from "class-variance-authority";

import { cn } from "@/lib/utils";

/**
 * Buttons: 56px tall (48px small), 14px radius, bold, press feedback scale(.98).
 * Heights are in rem so they grow with the A / A+ / A++ text size.
 */
const buttonVariants = cva(
  "inline-flex select-none items-center justify-center gap-2.5 whitespace-nowrap font-bold transition-[transform,background-color,border-color,color] duration-150 ease-civic motion-safe:active:scale-[.98] disabled:pointer-events-none disabled:opacity-50 [&_svg]:pointer-events-none [&_svg]:size-[1.25em] [&_svg]:shrink-0",
  {
    variants: {
      variant: {
        primary: "border border-transparent bg-primary text-white shadow-1 hover:bg-primary-hover",
        secondary: "border border-line-strong bg-surface text-ink hover:bg-surface-2",
        soft: "border border-primary-line bg-primary-soft text-primary hover:border-primary",
        ghost: "border border-transparent bg-transparent text-muted hover:bg-surface-2 hover:text-ink",
        danger: "border border-transparent bg-danger text-white shadow-1 hover:opacity-90",
        link: "border-0 bg-transparent px-0 text-primary underline-offset-4 hover:underline",
      },
      size: {
        default: "min-h-[3.5rem] rounded-btn px-6 text-body",
        sm: "min-h-12 rounded-tile px-4 text-small",
        icon: "h-12 min-w-12 rounded-tile px-2.5 text-small",
      },
      block: {
        true: "w-full",
        false: "",
      },
    },
    defaultVariants: {
      variant: "primary",
      size: "default",
      block: false,
    },
  },
);

export interface ButtonProps
  extends React.ButtonHTMLAttributes<HTMLButtonElement>,
    VariantProps<typeof buttonVariants> {
  asChild?: boolean;
}

const Button = React.forwardRef<HTMLButtonElement, ButtonProps>(
  ({ className, variant, size, block, asChild = false, type, ...props }, ref) => {
    const Comp = asChild ? Slot : "button";
    return (
      <Comp
        className={cn(buttonVariants({ variant, size, block, className }))}
        ref={ref}
        {...(asChild ? {} : { type: type ?? "button" })}
        {...props}
      />
    );
  },
);
Button.displayName = "Button";

export { Button, buttonVariants };
