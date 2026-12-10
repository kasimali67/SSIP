"use client";

import { ArrowLeft } from "lucide-react";
import Link from "next/link";
import type { ReactNode } from "react";

import { StepIndicator } from "@/components/common/StepIndicator";
import { useLanguage } from "@/lib/LanguageContext";
import { cn } from "@/lib/utils";

type PageHeaderProps = {
  title: ReactNode;
  lead?: ReactNode;
  eyebrow?: ReactNode;
  /** Back link shown above the title (48px target). */
  back?: { href: string; label?: string };
  step?: { current: number; total: number };
  /** Smaller English line under the title when the page is in Hindi or Gujarati. */
  english?: string;
  actions?: ReactNode;
  className?: string;
};

/** Page title block: back link, step segments, eyebrow, h1, lead. One per page. */
export function PageHeader({ title, lead, eyebrow, back, step, english, actions, className }: PageHeaderProps) {
  const { t, lang } = useLanguage();
  return (
    <div className={cn("flex flex-col gap-4 pb-6 pt-4 md:pb-8 md:pt-8", className)}>
      {back ? (
        <Link
          href={back.href}
          className="-ml-2 inline-flex min-h-12 items-center gap-2 self-start rounded-tile px-2 text-small font-semibold text-muted transition-colors hover:bg-surface-2 hover:text-ink"
        >
          <ArrowLeft aria-hidden className="size-5" />
          {back.label ?? t("nav.back")}
        </Link>
      ) : null}
      {step ? <StepIndicator current={step.current} total={step.total} /> : null}
      <div className="flex flex-col gap-3 md:flex-row md:items-end md:justify-between md:gap-6">
        <div className="flex min-w-0 flex-col gap-2">
          {eyebrow ? (
            <span className="inline-flex items-center gap-1.5 self-start rounded-full bg-primary-soft px-3 py-1 text-caption font-semibold text-primary">
              {eyebrow}
            </span>
          ) : null}
          <h1 className="type-h2 text-ink">{title}</h1>
          {english && lang !== "en" ? (
            <p lang="en" className="text-small font-medium text-muted">
              {english}
            </p>
          ) : null}
          {lead ? <p className="text-body text-muted">{lead}</p> : null}
        </div>
        {actions ? <div className="flex shrink-0 flex-wrap gap-2">{actions}</div> : null}
      </div>
    </div>
  );
}
