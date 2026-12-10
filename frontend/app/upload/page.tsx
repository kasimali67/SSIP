"use client";

import { FeatureGate } from "@/components/common/FeatureGate";
import { PageHeader } from "@/components/common/PageHeader";
import { DocumentUpload } from "@/components/upload/DocumentUpload";
import { useLanguage } from "@/lib/LanguageContext";

export default function UploadPage() {
  const { t, tEn } = useLanguage();
  return (
    <FeatureGate feature="camera_upload">
      <div className="page max-w-[960px]">
        <PageHeader back={{ href: "/" }} title={t("upload.title")} english={tEn("upload.title")} lead={t("upload.lead")} />
        <DocumentUpload />
      </div>
    </FeatureGate>
  );
}
