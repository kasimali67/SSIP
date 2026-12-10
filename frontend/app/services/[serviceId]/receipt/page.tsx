"use client";

import { ClipboardList, FileCheck2, FileDown, FlaskConical, Home, Printer, ReceiptText } from "lucide-react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";

import { DemoNotice } from "@/components/common/DemoNotice";
import { IconTile } from "@/components/common/IconTile";
import { PageHeader } from "@/components/common/PageHeader";
import { EmptyState, SkeletonCard } from "@/components/common/States";
import { SummaryRow } from "@/components/common/SummaryRow";
import { BottomActionBar } from "@/components/shell/BottomActionBar";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { getApplication, type ApplicationState } from "@/lib/applicationStore";
import { useFeatures } from "@/lib/features";
import { addApplication, loadTracker, newApplication, saveTracker } from "@/lib/tracker";
import { LOCALE_TAGS } from "@/lib/i18n/dictionaries";
import { useLanguage } from "@/lib/LanguageContext";
import { getService, serviceKeys } from "@/lib/services";

/**
 * Demo acknowledgement. Deliberately not receipt-like: no QR code, no department
 * row, no "official" wording, and the fee is shown as "demo, not charged".
 */
export default function AcknowledgementPage() {
  const params = useParams<{ serviceId: string }>();
  const { t, tEn, lang } = useLanguage();
  const service = getService(params.serviceId);

  // sessionStorage and the clock are read after mount (reading them during render caused a hydration error).
  const [state, setState] = useState<{ application: ApplicationState; now: Date } | null>(null);
  useEffect(() => setState({ application: getApplication(), now: new Date() }), []);

  // Round 2: the demo application appears in "My applications" (this device only).
  const { features } = useFeatures();
  const [tracked, setTracked] = useState(false);
  useEffect(() => {
    if (!state) return;
    const { application } = state;
    if (!features.tracker || !application.refId || !service || application.serviceId !== service.id) return;
    saveTracker(addApplication(loadTracker(), newApplication(application.refId, service.id, state.now)));
    setTracked(true);
  }, [features.tracker, state, service]);

  const header = <PageHeader step={{ current: 4, total: 4 }} title={t("ack.title")} english={tEn("ack.title")} lead={t("ack.subtitle")} />;

  if (!state) {
    return (
      <div className="page max-w-[720px]">
        {header}
        <SkeletonCard lines={4} />
      </div>
    );
  }

  const { application, now } = state;
  if (!service || application.serviceId !== service.id || !application.refId) {
    return (
      <div className="page max-w-[720px]">
        {header}
        <EmptyState
          icon={ReceiptText}
          title={t("ack.empty.title")}
          body={t("ack.empty.body")}
          action={
            <Button asChild variant="secondary">
              <Link href="/#services">{t("actions.chooseService")}</Link>
            </Button>
          }
        />
      </div>
    );
  }

  const keys = serviceKeys(service.id);
  const locale = LOCALE_TAGS[lang];

  return (
    <div className="page max-w-[720px]">
      {header}
      <div className="flex flex-col gap-6">
        <Card raised className="flex flex-col gap-2 p-4 md:p-6">
          <div className="flex items-center gap-3 pb-2">
            <IconTile icon={FileCheck2} />
            <div className="min-w-0">
              <h2 className="type-h3 text-ink">{t(keys.name)}</h2>
              <p className="inline-flex items-center gap-1.5 text-caption font-semibold text-accent-ink">
                <FlaskConical aria-hidden className="size-4" />
                {t("demo.tag")}
              </p>
            </div>
          </div>
          <dl>
            <SummaryRow label={t("ack.reference")} value={application.refId} mono />
            <SummaryRow label={t("ack.service")} value={t(keys.name)} />
            <SummaryRow label={t("ack.applicant")} value={application.fields.fullName || t("fee.applicantUnknown")} />
            <SummaryRow label={t("ack.fee")} value={`₹${service.demoFee}`} mono />
            <SummaryRow label={t("ack.date")} value={now.toLocaleDateString(locale, { day: "numeric", month: "long", year: "numeric" })} />
            <SummaryRow label={t("ack.time")} value={now.toLocaleTimeString(locale, { hour: "2-digit", minute: "2-digit" })} />
            <SummaryRow label={t("ack.status")} value={t("ack.statusValue")} />
          </dl>
        </Card>

        <DemoNotice title={t("fee.notice")}>{t("ack.disclaimer")}</DemoNotice>

        {features.pdf_prefill || features.tracker ? (
          <div className="flex flex-col gap-3">
            {tracked ? (
              <p role="status" className="flex items-center gap-2 text-small font-semibold text-primary">
                <ClipboardList aria-hidden className="size-5" />
                {t("track.added")}
              </p>
            ) : null}
            <div className="flex flex-wrap gap-2">
              {features.pdf_prefill ? (
                <Button asChild variant="soft" size="sm">
                  <Link href={`/services/${service.id}/prefill`}>
                    <FileDown aria-hidden />
                    {t("prefill.open")}
                  </Link>
                </Button>
              ) : null}
              {features.tracker ? (
                <Button asChild variant="soft" size="sm">
                  <Link href="/track">
                    <ClipboardList aria-hidden />
                    {t("track.title")}
                  </Link>
                </Button>
              ) : null}
            </div>
          </div>
        ) : null}

        <BottomActionBar>
          <Button variant="secondary" onClick={() => window.print()} className="md:flex-none">
            <Printer aria-hidden />
            <span className="max-sm:sr-only">{t("ack.print")}</span>
          </Button>
          <Button asChild className="flex-1 md:flex-none">
            <Link href="/">
              <Home aria-hidden />
              {t("ack.home")}
            </Link>
          </Button>
        </BottomActionBar>
      </div>
    </div>
  );
}
