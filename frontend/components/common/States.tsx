"use client";

import type { LucideIcon } from "lucide-react";
import { CircleAlert, Inbox, RotateCw } from "lucide-react";
import type { ReactNode } from "react";

import { IconTile } from "@/components/common/IconTile";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { useLanguage } from "@/lib/LanguageContext";
import { cn } from "@/lib/utils";

/** Placeholder card while something loads. Announces "Loading…" once to screen readers. */
export function SkeletonCard({ lines = 3, className }: { lines?: number; className?: string }) {
  const { t } = useLanguage();
  return (
    <Card className={cn("flex flex-col gap-3 p-4 md:p-6", className)} aria-busy="true">
      <span className="sr-only" role="status">
        {t("state.loading")}
      </span>
      <div className="flex items-center gap-4">
        <Skeleton className="size-12 rounded-tile" />
        <Skeleton className="h-5 w-1/2 rounded-full" />
      </div>
      {Array.from({ length: lines }, (_, index) => (
        <Skeleton key={index} className={cn("h-4 rounded-full", index === lines - 1 ? "w-2/3" : "w-full")} />
      ))}
    </Card>
  );
}

export function EmptyState({
  icon = Inbox,
  title,
  body,
  action,
  className,
}: {
  icon?: LucideIcon;
  title: ReactNode;
  body?: ReactNode;
  action?: ReactNode;
  className?: string;
}) {
  return (
    <Card className={cn("flex flex-col items-center gap-3 px-6 py-10 text-center", className)}>
      <IconTile icon={icon} />
      <h2 className="type-h3 text-ink">{title}</h2>
      {body ? <p className="max-w-prose text-small text-muted">{body}</p> : null}
      {action ? <div className="mt-2">{action}</div> : null}
    </Card>
  );
}

export function ErrorState({
  title,
  body,
  onRetry,
  className,
}: {
  title?: ReactNode;
  body?: ReactNode;
  onRetry?: () => void;
  className?: string;
}) {
  const { t } = useLanguage();
  return (
    <Card role="alert" className={cn("flex flex-col items-center gap-3 border-danger/30 px-6 py-10 text-center", className)}>
      <IconTile icon={CircleAlert} tone="danger" />
      <h2 className="type-h3 text-ink">{title ?? t("state.errorTitle")}</h2>
      <p className="max-w-prose text-small text-muted">{body ?? t("state.errorBody")}</p>
      {onRetry ? (
        <Button variant="secondary" size="sm" onClick={onRetry} className="mt-2">
          <RotateCw aria-hidden />
          {t("actions.tryAgain")}
        </Button>
      ) : null}
    </Card>
  );
}
