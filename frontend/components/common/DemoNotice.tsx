import { FlaskConical } from "lucide-react";
import type { ReactNode } from "react";

import { cn } from "@/lib/utils";

/** Body-size demo notice: accent-soft fill, ink text, flask icon in accent-ink. */
export function DemoNotice({ title, children, className }: { title: ReactNode; children?: ReactNode; className?: string }) {
  return (
    <div role="note" className={cn("flex items-start gap-3 rounded-btn border border-accent-line bg-accent-soft p-4 text-ink", className)}>
      <FlaskConical aria-hidden className="mt-0.5 size-6 shrink-0 text-accent-ink" />
      <div className="flex flex-col gap-1">
        <p className="text-body font-bold">{title}</p>
        {children ? <p className="text-body">{children}</p> : null}
      </div>
    </div>
  );
}
