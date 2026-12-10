import * as React from "react";

import { cn } from "@/lib/utils";

/** 48px pill. "soft" = primary-soft (sources), "plain" = white with a strong hairline (suggestions). */
export const Chip = React.forwardRef<
  HTMLButtonElement,
  React.ButtonHTMLAttributes<HTMLButtonElement> & { tone?: "soft" | "plain" }
>(({ className, tone = "soft", type, ...props }, ref) => (
  <button
    ref={ref}
    type={type ?? "button"}
    className={cn(
      "inline-flex min-h-12 shrink-0 items-center gap-1.5 rounded-full border px-3.5 py-1 text-left text-caption font-semibold leading-snug transition-colors duration-150 ease-civic motion-safe:active:scale-[.98] disabled:opacity-50 [&_svg]:size-4 [&_svg]:shrink-0",
      tone === "soft" && "border-primary-line bg-primary-soft text-primary hover:border-primary",
      tone === "plain" && "border-line-strong bg-surface text-ink hover:bg-surface-2",
      className,
    )}
    {...props}
  />
));
Chip.displayName = "Chip";
