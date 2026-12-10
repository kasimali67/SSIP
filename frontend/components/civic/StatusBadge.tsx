"use client";

import { CircleCheck, CircleX, Clock, TriangleAlert, type LucideIcon } from "lucide-react";

import type { TranslationKey } from "@/lib/i18n/dictionaries";
import { useLanguage } from "@/lib/LanguageContext";
import { cn } from "@/lib/utils";

export type CivicStatus = "verified" | "review" | "mismatch" | "pending";

// Done = primary (no separate green); needs a look = accent-soft with accent-ink text; mismatch = danger.
const STYLES: Record<CivicStatus, { icon: LucideIcon; className: string; label: TranslationKey }> = {
  verified: { icon: CircleCheck, className: "border-primary-line bg-primary-soft text-primary", label: "status.verified" },
  review: { icon: TriangleAlert, className: "border-accent-line bg-accent-soft text-accent-ink", label: "status.review" },
  mismatch: { icon: CircleX, className: "border-danger/30 bg-danger-soft text-danger", label: "status.mismatch" },
  pending: { icon: Clock, className: "border-line-strong bg-surface-2 text-muted", label: "status.pending" },
};

/** Icon + colour + words: status is never carried by colour alone. */
export function StatusBadge({ status, className }: { status: CivicStatus; className?: string }) {
  const { t } = useLanguage();
  const { icon: Icon, className: tone, label } = STYLES[status];
  return (
    <span className={cn("inline-flex min-h-9 items-center gap-1.5 rounded-full border px-3 text-caption font-bold", tone, className)}>
      <Icon aria-hidden className="size-[18px] shrink-0" />
      {t(label)}
    </span>
  );
}
