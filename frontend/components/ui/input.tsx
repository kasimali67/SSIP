import * as React from "react";

import { cn } from "@/lib/utils";

/** 56px input, line-strong border, primary focus ring (global :focus-visible outline). */
const Input = React.forwardRef<HTMLInputElement, React.ComponentProps<"input">>(
  ({ className, type, ...props }, ref) => (
    <input
      type={type}
      className={cn(
        "flex min-h-[3.5rem] w-full rounded-btn border border-line-strong bg-surface px-4 text-body text-ink shadow-1 transition-colors placeholder:text-muted focus-visible:border-primary disabled:cursor-not-allowed disabled:bg-surface-2 disabled:text-muted",
        className,
      )}
      ref={ref}
      {...props}
    />
  ),
);
Input.displayName = "Input";

export { Input };
