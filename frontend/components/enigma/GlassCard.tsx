import type { ReactNode } from "react";

export function GlassCard({
  title,
  children,
  className = "",
}: {
  title?: string;
  children: ReactNode;
  className?: string;
}) {
  return (
    <section className={`glass-panel rounded-2xl p-5 ${className}`}>
      {title ? (
        <h2 className="mb-4 text-sm font-semibold uppercase tracking-wider text-[var(--ed-text-dim)]">
          {title}
        </h2>
      ) : null}
      {children}
    </section>
  );
}
