"use client";

import { useLanguage } from "@/lib/LanguageContext";
import { TEXT_SIZES, TEXT_SIZE_LABELS, useTextSize } from "@/lib/textSize";
import { cn } from "@/lib/utils";

/** Desktop: segmented A / A+ / A++. Phone: one 48px button that cycles. */
export function TextSizeToggle() {
  const { t } = useLanguage();
  const { size, setSize, cycle } = useTextSize();

  return (
    <>
      <button
        type="button"
        onClick={cycle}
        aria-label={t("textSize.change", { size: t(`textSize.${size}`) })}
        className="inline-grid h-12 min-w-12 shrink-0 place-items-center rounded-tile border border-line bg-surface px-2.5 text-small font-bold text-ink transition-colors hover:bg-surface-2 md:hidden"
      >
        <span lang="en">{TEXT_SIZE_LABELS[size]}</span>
      </button>

      <div
        role="group"
        aria-label={t("textSize.label")}
        className="hidden shrink-0 overflow-hidden rounded-btn border border-line bg-surface md:inline-flex"
      >
        {TEXT_SIZES.map((option) => (
          <button
            key={option}
            type="button"
            aria-pressed={option === size}
            aria-label={t(`textSize.${option}`)}
            onClick={() => setSize(option)}
            className={cn(
              "min-h-12 min-w-12 border-l border-line px-3 text-small font-bold transition-colors first:border-l-0",
              option === size ? "bg-primary-soft text-primary" : "text-muted hover:bg-surface-2 hover:text-ink",
            )}
          >
            <span lang="en" aria-hidden>
              {TEXT_SIZE_LABELS[option]}
            </span>
          </button>
        ))}
      </div>
    </>
  );
}
