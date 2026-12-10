"use client";

import { useLanguage } from "@/lib/LanguageContext";
import { cn } from "@/lib/utils";

/** Segmented progress ("Step 2 of 4"). Replaces the old StepProgress and Stepper. */
export function StepIndicator({
  current,
  total,
  label,
  className,
}: {
  current: number;
  total: number;
  /** Name of the current step, shown after "Step n of total". */
  label?: string;
  className?: string;
}) {
  const { t } = useLanguage();
  const text = t("journey.step", { n: current, total });
  return (
    <div className={cn("flex flex-col gap-2", className)}>
      <div
        role="progressbar"
        aria-label={t("journey.label")}
        aria-valuemin={1}
        aria-valuemax={total}
        aria-valuenow={current}
        aria-valuetext={label ? `${text}: ${label}` : text}
        className="grid gap-1.5"
        style={{ gridTemplateColumns: `repeat(${total}, minmax(0, 1fr))` }}
      >
        {Array.from({ length: total }, (_, index) => (
          <span
            key={index}
            className={cn("h-1.5 rounded-full transition-colors", index < current ? "bg-primary" : "bg-line-strong")}
          />
        ))}
      </div>
      <p className="text-caption font-medium text-muted">
        {text}
        {label ? <span className="text-ink"> · {label}</span> : null}
      </p>
    </div>
  );
}
