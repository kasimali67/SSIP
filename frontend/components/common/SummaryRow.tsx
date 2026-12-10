import type { ReactNode } from "react";

/** Label / value row with a hairline between rows (fee summary, acknowledgement). */
export function SummaryRow({ label, value, mono = false }: { label: ReactNode; value: ReactNode; mono?: boolean }) {
  return (
    <div className="flex flex-col gap-0.5 border-t border-line py-3 first:border-t-0 sm:flex-row sm:items-baseline sm:justify-between sm:gap-4">
      <dt className="text-small text-muted">{label}</dt>
      <dd className={mono ? "text-body font-bold tabular-nums tracking-[0.02em] text-ink" : "text-body font-semibold text-ink sm:text-right"}>
        {value}
      </dd>
    </div>
  );
}
