"use client";

import { AskChat } from "@/components/ask/AskChat";
import { FeatureGate } from "@/components/common/FeatureGate";
import { PageHeader } from "@/components/common/PageHeader";
import { useLanguage } from "@/lib/LanguageContext";

export default function AskPage() {
  const { t, tEn } = useLanguage();
  return (
    <FeatureGate feature="chat">
      <div className="page max-w-[800px]">
        <PageHeader back={{ href: "/" }} title={t("ask.title")} english={tEn("ask.title")} lead={t("ask.sub")} />
        <AskChat />
      </div>
    </FeatureGate>
  );
}
