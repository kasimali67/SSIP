"use client";

import { ArrowRight, Camera, FileCheck2, ListChecks, MessageCircle, PencilLine, SearchX } from "lucide-react";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useEffect, useState, type CSSProperties } from "react";

import { ChatInterface } from "@/components/chat/ChatInterface";
import { IconTile } from "@/components/common/IconTile";
import { PageHeader } from "@/components/common/PageHeader";
import { EmptyState } from "@/components/common/States";
import { SERVICE_ICONS } from "@/components/home/ServiceIcon";
import { BottomActionBar } from "@/components/shell/BottomActionBar";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { saveApplication, type ApplicationState } from "@/lib/applicationStore";
import { useFeatures } from "@/lib/features";
import { useLanguage } from "@/lib/LanguageContext";
import { getService, serviceKeys, type ServiceField } from "@/lib/services";
import { loadPendingFields } from "@/lib/verificationStore";

/** Fields read from a confirmed upload (/upload → Confirm) pre-fill the "From your document" group. */
const FROM_UPLOAD: Record<string, "name" | "dob"> = { fullName: "name", dob: "dob" };

export default function ServiceDetailsPage() {
  const params = useParams<{ serviceId: string }>();
  const router = useRouter();
  const { t, tEn } = useLanguage();
  const { features } = useFeatures();
  const service = getService(params.serviceId);
  const [fields, setFields] = useState<Record<string, string>>({});

  // sessionStorage is read after mount so server and first client render match.
  useEffect(() => {
    const pending = loadPendingFields();
    if (!pending) return;
    const prefill: Record<string, string> = {};
    for (const [fieldKey, pendingKey] of Object.entries(FROM_UPLOAD)) {
      const value = pending[pendingKey].value;
      if (value) prefill[fieldKey] = value;
    }
    setFields((current) => ({ ...prefill, ...current }));
  }, []);

  if (!service) {
    return (
      <div className="page py-10 md:py-20">
        <EmptyState
          icon={SearchX}
          title={t("service.notFound.title")}
          body={t("service.notFound.body")}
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
  const fromDocument = service.fields.filter((field) => field.source === "ocr");
  const toAdd = service.fields.filter((field) => field.source === "manual");

  const continueToFee = () => {
    const application: ApplicationState = {
      serviceId: service.id,
      fields,
      step: 2,
      paymentStatus: "pending",
      workerStatus: "idle",
      refId: null,
    };
    saveApplication(application);
    router.push(`/services/${service.id}/payment`);
  };

  const renderField = (field: ServiceField, placeholder: string) => (
    <div key={field.key} className="flex flex-col gap-2">
      <Label htmlFor={`field-${field.key}`}>
        {t(field.labelKey)}
        {field.required ? <span className="ml-1.5 font-medium text-muted">({t("service.required")})</span> : null}
      </Label>
      <Input
        id={`field-${field.key}`}
        value={fields[field.key] ?? ""}
        inputMode={field.inputMode}
        required={field.required}
        placeholder={placeholder}
        autoComplete="off"
        onChange={(event) => setFields((current) => ({ ...current, [field.key]: event.target.value }))}
      />
    </div>
  );

  return (
    <div className="page">
      <PageHeader
        back={{ href: "/#services", label: t("nav.services") }}
        step={{ current: 1, total: 4 }}
        title={t(keys.name)}
        english={tEn(keys.name)}
        lead={t("home.services.issuedBy", { authority: t(keys.authority) })}
      />

      <div
        className="grid grid-cols-1 items-start gap-6 lg:grid-cols-[minmax(0,1fr)_420px] lg:gap-8"
      >
        {/* Form */}
        <form
          id="service-form"
          onSubmit={(event) => {
            event.preventDefault();
            continueToFee();
          }}
          className="flex flex-col gap-6"
        >
          <Card className="enter flex flex-col gap-5 p-4 md:p-6">
            <div className="flex items-center gap-3">
              <IconTile icon={FileCheck2} />
              <div>
                <h2 className="type-h3 text-ink">{t("service.fromDocument.title")}</h2>
                <p className="text-small text-muted">{t("upload.check.body")}</p>
              </div>
            </div>
            {fromDocument.map((field) => renderField(field, t("service.fromDocument.placeholder")))}
            <div className="flex flex-wrap gap-2">
              {features.camera_upload ? (
                <Button asChild variant="soft" size="sm">
                  <Link href="/upload">
                    <Camera aria-hidden />
                    {t("actions.uploadDocument")}
                  </Link>
                </Button>
              ) : null}
              {features.checklist ? (
                <Button asChild variant="secondary" size="sm">
                  <Link href={`/checklist/${service.id}`}>
                    <ListChecks aria-hidden />
                    {t("checklist.open")}
                  </Link>
                </Button>
              ) : null}
            </div>
          </Card>

          <Card className="enter flex flex-col gap-5 p-4 md:p-6" style={{ "--i": 1 } as CSSProperties}>
            <div className="flex items-center gap-3">
              <IconTile icon={PencilLine} />
              <h2 className="type-h3 text-ink">{t("service.update.title")}</h2>
            </div>
            {toAdd.map((field) => renderField(field, t("service.update.placeholder")))}
          </Card>

          <BottomActionBar className="md:flex-col">
            <Button type="submit" form="service-form" className="flex-1 md:flex-none">
              {t("service.continue")}
              <ArrowRight aria-hidden />
            </Button>
          </BottomActionBar>
          <p className="-mt-3 hidden text-small text-muted md:block">{t("service.feeNote")}</p>
        </form>

        {/* Assistant */}
        {features.chat ? (
          <aside aria-labelledby="assistant-title" className="enter lg:sticky lg:top-24" style={{ "--i": 2 } as CSSProperties}>
            <Card className="overflow-hidden">
              <div className="flex items-center gap-3 border-b border-line p-4">
                <IconTile icon={SERVICE_ICONS[service.icon]} />
                <div className="min-w-0">
                  <h2 id="assistant-title" className="flex items-center gap-2 text-body font-bold text-ink">
                    <MessageCircle aria-hidden className="size-5 text-primary" />
                    {t("service.assistant.title")}
                  </h2>
                  <p className="text-caption text-muted">{t("service.assistant.sub")}</p>
                </div>
              </div>
              <div className="h-[520px]">
                <ChatInterface
                  serviceId={service.id}
                  onDocumentConfirmed={(document) =>
                    setFields((current) => {
                      const next = { ...current };
                      for (const [fieldKey, documentKey] of Object.entries(FROM_UPLOAD)) {
                        if (service.fields.some((field) => field.key === fieldKey) && document[documentKey]) {
                          next[fieldKey] = document[documentKey];
                        }
                      }
                      return next;
                    })
                  }
                />
              </div>
            </Card>
          </aside>
        ) : null}
      </div>
    </div>
  );
}
