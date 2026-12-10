"use client";

import { Check, Loader2 } from "lucide-react";
import { useParams, useRouter } from "next/navigation";
import { useEffect, useState, type CSSProperties } from "react";

import { PageHeader } from "@/components/common/PageHeader";
import { Card } from "@/components/ui/card";
import { getApplication, saveApplication } from "@/lib/applicationStore";
import type { TranslationKey } from "@/lib/i18n/dictionaries";
import { useLanguage } from "@/lib/LanguageContext";
import { cn } from "@/lib/utils";

/**
 * Honest demo step: the details stay in this browser tab (sessionStorage) and a
 * demo reference number is made locally. Nothing is submitted anywhere.
 */
const STEPS: TranslationKey[] = ["processing.step1", "processing.step2", "processing.step3"];
const STEP_MS = 800;

function demoReference(): string {
  const suffix = Math.random().toString(16).slice(2, 6).toUpperCase();
  return `DEMO-${new Date().getFullYear()}-${suffix}`;
}

export default function ProcessingPage() {
  const params = useParams<{ serviceId: string }>();
  const router = useRouter();
  const { t, tEn } = useLanguage();
  const [done, setDone] = useState(0);

  useEffect(() => {
    const interval = window.setInterval(() => setDone((count) => Math.min(count + 1, STEPS.length)), STEP_MS);
    const finish = window.setTimeout(() => {
      saveApplication({
        ...getApplication(),
        serviceId: params.serviceId,
        refId: demoReference(),
        step: 4,
        workerStatus: "complete",
      });
      router.push(`/services/${params.serviceId}/receipt`);
    }, STEP_MS * STEPS.length + 300);
    return () => {
      window.clearInterval(interval);
      window.clearTimeout(finish);
    };
  }, [params.serviceId, router]);

  return (
    <div className="page max-w-[720px]">
      <PageHeader step={{ current: 3, total: 4 }} title={t("processing.title")} english={tEn("processing.title")} />
      <Card className="p-4 md:p-6">
        <ol className="flex flex-col gap-4" aria-live="polite">
          {STEPS.map((key, index) => {
            const complete = index < done;
            const active = index === done;
            return (
              <li key={key} className="enter flex items-center gap-4" style={{ "--i": index } as CSSProperties}>
                <span
                  aria-hidden
                  className={cn(
                    "grid size-8 shrink-0 place-items-center rounded-full",
                    complete ? "bg-primary text-white" : "border-2 border-line-strong text-muted",
                  )}
                >
                  {complete ? (
                    <Check className="size-[18px]" strokeWidth={2.25} />
                  ) : active ? (
                    <Loader2 className="size-[18px] animate-spin" />
                  ) : null}
                </span>
                <span className={cn("text-body", complete ? "font-semibold text-ink" : "text-muted")}>{t(key)}</span>
              </li>
            );
          })}
        </ol>
        <p className="mt-6 border-t border-line pt-4 text-small text-muted">{t("processing.note")}</p>
      </Card>
    </div>
  );
}
