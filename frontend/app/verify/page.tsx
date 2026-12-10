"use client";

import { Suspense } from "react";

import { PageHeader } from "@/components/common/PageHeader";
import { SkeletonCard } from "@/components/common/States";
import { VerifyFlow } from "@/components/verification/VerifyFlow";
import { useLanguage } from "@/lib/LanguageContext";

export default function VerifyPage() {
  const { t, tEn } = useLanguage();
  return (
    <div className="page max-w-[800px]">
      <PageHeader back={{ href: "/upload" }} title={t("verify.title")} english={tEn("verify.title")} />
      <Suspense fallback={<SkeletonCard lines={3} />}>
        <VerifyFlow />
      </Suspense>
    </div>
  );
}
