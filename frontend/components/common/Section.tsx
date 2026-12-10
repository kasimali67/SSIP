import type { ReactNode } from "react";

import { cn } from "@/lib/utils";

/** Page section with an optional h2 and lead. "surface" tone gives a white full-width band. */
export function Section({
  id,
  title,
  lead,
  children,
  tone = "plain",
  className,
}: {
  id?: string;
  title?: ReactNode;
  lead?: ReactNode;
  children: ReactNode;
  tone?: "plain" | "surface";
  className?: string;
}) {
  return (
    <section
      id={id}
      aria-labelledby={id && title ? `${id}-title` : undefined}
      className={cn(
        "scroll-mt-24 py-10 md:py-20",
        tone === "surface" && "border-y border-line bg-surface",
        className,
      )}
    >
      <div className="page flex flex-col gap-6 md:gap-8">
        {title || lead ? (
          <div className="flex flex-col gap-2">
            {title ? (
              <h2 id={id ? `${id}-title` : undefined} className="type-h2 text-ink">
                {title}
              </h2>
            ) : null}
            {lead ? <p className="type-lead">{lead}</p> : null}
          </div>
        ) : null}
        {children}
      </div>
    </section>
  );
}
