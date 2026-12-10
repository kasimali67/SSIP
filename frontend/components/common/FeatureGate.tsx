"use client";

import { Clock } from "lucide-react";
import Link from "next/link";
import type { ReactNode } from "react";

import { EmptyState } from "@/components/common/States";
import { Button } from "@/components/ui/button";
import { useFeature, type FeatureName } from "@/lib/features";
import { useLanguage } from "@/lib/LanguageContext";

/** Shown on the route of a feature that is switched off by FEATURE_PRESET / FEATURE_*. */
export function ComingSoon() {
  const { t } = useLanguage();
  return (
    <div className="page py-10 md:py-20">
      <EmptyState
        icon={Clock}
        title={t("soon.title")}
        body={t("soon.body")}
        action={
          <Button asChild variant="secondary">
            <Link href="/">{t("actions.home")}</Link>
          </Button>
        }
      />
    </div>
  );
}

export function FeatureGate({ feature, children }: { feature: FeatureName; children: ReactNode }) {
  const enabled = useFeature(feature);
  return enabled ? <>{children}</> : <ComingSoon />;
}
