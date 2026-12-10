import type { LucideIcon } from "lucide-react";

import { cn } from "@/lib/utils";

/** 48px rounded tile with a 24px lucide icon (primary-soft by default). */
export function IconTile({
  icon: Icon,
  tone = "primary",
  className,
}: {
  icon: LucideIcon;
  tone?: "primary" | "accent" | "danger" | "plain";
  className?: string;
}) {
  return (
    <span
      aria-hidden
      className={cn(
        "grid size-12 shrink-0 place-items-center rounded-tile",
        tone === "primary" && "bg-primary-soft text-primary",
        tone === "accent" && "border border-accent-line bg-accent-soft text-accent-ink",
        tone === "danger" && "bg-danger-soft text-danger",
        tone === "plain" && "bg-surface-2 text-ink",
        className,
      )}
    >
      <Icon className="size-6" />
    </span>
  );
}
