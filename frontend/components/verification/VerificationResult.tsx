"use client";

import { CircleCheck, CircleX, TriangleAlert } from "lucide-react";
import { BilingualText } from "@/components/civic/BilingualText";
import { StatusBadge, type CivicStatus } from "@/components/civic/StatusBadge";
import { Card } from "@/components/ui/card";
import type { TranslationKey } from "@/lib/i18n/dictionaries";
import { useLanguage } from "@/lib/LanguageContext";
import type { ComparedField, CrossVerificationResult, FieldStatus, OverallStatus } from "@/lib/api/verification";

const FIELD_LABELS: Record<ComparedField, TranslationKey> = {
  name: "fields.name",
  dob: "fields.dob",
  id_last4: "fields.idLast4",
};

const REASON_KEYS: Record<string, TranslationKey> = {
  exact: "reasons.exact",
  minor_spelling_difference: "reasons.minor_spelling_difference",
  name_differs: "reasons.name_differs",
  different_script: "reasons.different_script",
  year_only: "reasons.year_only",
  date_differs: "reasons.date_differs",
  unreadable_date: "reasons.unreadable_date",
  id_differs: "reasons.id_differs",
  not_found: "reasons.not_found",
};

const FIELD_TO_CIVIC: Record<FieldStatus, CivicStatus> = {
  match: "verified",
  review: "review",
  missing: "review",
  mismatch: "mismatch",
};

const OVERALL = {
  verified: { icon: CircleCheck, tone: "border-primary-line bg-primary-soft text-ink [&>svg]:text-primary", key: "overall.verified" },
  needs_review: { icon: TriangleAlert, tone: "border-accent-line bg-accent-soft text-ink [&>svg]:text-accent-ink", key: "overall.needs_review" },
  mismatch: { icon: CircleX, tone: "border-danger/30 bg-danger-soft text-ink [&>svg]:text-danger", key: "overall.mismatch" },
} satisfies Record<OverallStatus, { icon: typeof CircleCheck; tone: string; key: TranslationKey }>;

export function VerificationResult({ result }: { result: CrossVerificationResult }) {
  const { t } = useLanguage();
  const summary = OVERALL[result.overall];
  const SummaryIcon = summary.icon;

  return (
    <section aria-live="polite" className="flex flex-col gap-4">
      <div className={`flex items-start gap-3 rounded-card border p-4 md:p-5 ${summary.tone}`}>
        <SummaryIcon aria-hidden className="mt-0.5 size-7 shrink-0" />
        <p className="type-h3">{t(summary.key)}</p>
      </div>

      <div role="list" className="flex flex-col gap-3">
        {result.fields.map((item) => (
          <Card key={item.field} role="listitem" className="p-4 md:p-5">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <BilingualText k={FIELD_LABELS[item.field]} />
              <StatusBadge status={FIELD_TO_CIVIC[item.status]} />
            </div>
            <dl className="mt-3 grid gap-3 sm:grid-cols-2">
              <div>
                <dt className="text-small text-muted">{t("verify.yourDocument")}</dt>
                <dd className="break-words text-body font-semibold text-ink">{item.document_value ?? "—"}</dd>
              </div>
              <div>
                <dt className="text-small text-muted">
                  {t("verify.official")}
                  {result.is_sandbox && ` (${t("demo.short")})`}
                </dt>
                <dd className="break-words text-body font-semibold text-ink">{item.official_value ?? "—"}</dd>
              </div>
            </dl>
            <p className="mt-3 border-t border-line pt-3 text-small text-muted">{t(REASON_KEYS[item.reason] ?? "reasons.not_found")}</p>
          </Card>
        ))}
      </div>
      <p className="text-caption text-muted">{result.issuer}</p>
    </section>
  );
}
