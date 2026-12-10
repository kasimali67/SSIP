"use client";

import { Suspense } from "react";

import { PageHeader } from "@/components/common/PageHeader";
import { SkeletonCard } from "@/components/common/States";
import { SandboxConsent } from "@/components/verification/SandboxConsent";
import { useLanguage } from "@/lib/LanguageContext";

export default function SandboxConsentPage() {
  const { t } = useLanguage();
  return (
    <div className="page max-w-[720px]">
      <PageHeader title={t("consent.title")} lead={t("consent.simulated")} />
      <Suspense fallback={<SkeletonCard lines={4} />}>
        <SandboxConsent />
      </Suspense>
    </div>
  );
}
