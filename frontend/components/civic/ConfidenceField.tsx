"use client";

import { TriangleAlert } from "lucide-react";

import { BilingualText } from "@/components/civic/BilingualText";
import { Input } from "@/components/ui/input";
import type { TranslationKey } from "@/lib/i18n/dictionaries";
import { useLanguage } from "@/lib/LanguageContext";
import { cn } from "@/lib/utils";

const LOW_CONFIDENCE = 0.75;

type Props = {
  id: string;
  labelKey: TranslationKey;
  value: string;
  confidence: number;
  onChange: (value: string) => void;
  inputMode?: "text" | "numeric";
};

/** Every field we read stays editable; unclear ones are flagged with words, not just colour. */
export function ConfidenceField({ id, labelKey, value, confidence, onChange, inputMode = "text" }: Props) {
  const { t } = useLanguage();
  const low = confidence < LOW_CONFIDENCE;
  const warningId = `${id}-warning`;
  const qualityId = `${id}-quality`;
  return (
    <div className={cn("flex flex-col gap-2 rounded-card border p-4", low ? "border-accent-line bg-accent-soft" : "border-line bg-surface")}>
      <BilingualText as="label" htmlFor={id} k={labelKey} />
      <Input
        id={id}
        value={value}
        inputMode={inputMode}
        onChange={(event) => onChange(event.target.value)}
        aria-describedby={low ? `${warningId} ${qualityId}` : qualityId}
        aria-invalid={low || undefined}
      />
      {low ? (
        <p id={warningId} className="flex items-start gap-2 text-small font-medium text-accent-ink">
          <TriangleAlert aria-hidden className="mt-0.5 size-5 shrink-0" />
          {t("status.lowConfidence")}
        </p>
      ) : null}
      <p id={qualityId} className="text-caption text-muted">
        {t("fields.readQuality")}: {Math.round(confidence * 100)}%
      </p>
    </div>
  );
}
