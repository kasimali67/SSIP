"use client";

import { ArrowRight, Loader2, ReceiptText } from "lucide-react";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useEffect, useState } from "react";

import { DemoNotice } from "@/components/common/DemoNotice";
import { IconTile } from "@/components/common/IconTile";
import { PageHeader } from "@/components/common/PageHeader";
import { EmptyState, SkeletonCard } from "@/components/common/States";
import { SummaryRow } from "@/components/common/SummaryRow";
import { BottomActionBar } from "@/components/shell/BottomActionBar";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { getApplication, saveApplication, type ApplicationState } from "@/lib/applicationStore";
import { useLanguage } from "@/lib/LanguageContext";
import { getService, serviceKeys } from "@/lib/services";

/**
 * Fee summary (demo). There is no payment of any kind: no payment methods, no
 * card or UPI fields, no brands. "Continue (demo)" only moves to the next demo step.
 */
export default function FeeSummaryPage() {
  const params = useParams<{ serviceId: string }>();
  const router = useRouter();
  const { t, tEn } = useLanguage();
  const service = getService(params.serviceId);

  // sessionStorage is read after mount (reading it during render caused a hydration error).
  const [application, setApplication] = useState<ApplicationState | null>(null);
  const [working, setWorking] = useState(false);
  useEffect(() => setApplication(getApplication()), []);

  const header = (
    <PageHeader
      back={service ? { href: `/services/${service.id}` } : { href: "/#services" }}
      step={{ current: 2, total: 4 }}
      title={t("fee.title")}
      english={tEn("fee.title")}
    />
  );

  if (!application) {
    return (
      <div className="page max-w-[720px]">
        {header}
        <SkeletonCard lines={3} />
      </div>
    );
  }

  if (!service || application.serviceId !== service.id) {
    return (
      <div className="page max-w-[720px]">
        {header}
        <EmptyState
          icon={ReceiptText}
          title={t("fee.empty.title")}
          body={t("fee.empty.body")}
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
  const proceed = () => {
    setWorking(true);
    saveApplication({ ...application, paymentStatus: "paid", step: 3 });
    router.push(`/services/${service.id}/processing`);
  };

  return (
    <div className="page max-w-[720px]">
      {header}
      <div className="flex flex-col gap-6">
        <Card className="flex flex-col gap-2 p-4 md:p-6">
          <div className="flex items-center gap-3 pb-2">
            <IconTile icon={ReceiptText} />
            <h2 className="type-h3 text-ink">{t(keys.name)}</h2>
          </div>
          <dl>
            <SummaryRow label={t("fee.service")} value={t(keys.name)} />
            <SummaryRow label={t("fee.applicant")} value={application.fields.fullName || t("fee.applicantUnknown")} />
            <SummaryRow label={t("fee.amount")} value={`₹${service.demoFee}`} mono />
          </dl>
        </Card>

        <DemoNotice title={t("fee.notice")}>{t("fee.noticeBody")}</DemoNotice>

        <BottomActionBar>
          <Button onClick={proceed} disabled={working} className="flex-1 md:flex-none">
            {working ? <Loader2 aria-hidden className="animate-spin" /> : null}
            {working ? t("fee.working") : t("fee.continue")}
            {working ? null : <ArrowRight aria-hidden />}
          </Button>
        </BottomActionBar>
      </div>
    </div>
  );
}
