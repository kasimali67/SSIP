import type { LucideIcon } from "lucide-react";
import type { ReactNode } from "react";

import { IconTile } from "@/components/common/IconTile";
import { Card } from "@/components/ui/card";
import { cn } from "@/lib/utils";

/** One figure with a label. Only show numbers produced by a script that actually ran. */
export function StatCard({
  label,
  value,
  hint,
  icon,
  className,
}: {
  label: ReactNode;
  value: ReactNode;
  hint?: ReactNode;
  icon?: LucideIcon;
  className?: string;
}) {
  return (
    <Card className={cn("flex flex-col gap-3 p-4 md:p-6", className)}>
      {icon ? <IconTile icon={icon} /> : null}
      <p className="text-small font-semibold text-muted">{label}</p>
      <p className="text-[2rem] font-extrabold leading-none tracking-[-0.02em] text-ink tabular-nums">{value}</p>
      {hint ? <p className="text-caption text-muted">{hint}</p> : null}
    </Card>
  );
}
