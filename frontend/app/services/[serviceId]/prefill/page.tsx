"use client";

import { Download, FileText, FlaskConical, PenLine, SearchX } from "lucide-react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useCallback, useEffect, useRef, useState } from "react";

import { DemoNotice } from "@/components/common/DemoNotice";
import { FeatureGate } from "@/components/common/FeatureGate";
import { PageHeader } from "@/components/common/PageHeader";
import { EmptyState, ErrorState, SkeletonCard } from "@/components/common/States";
import { SummaryRow } from "@/components/common/SummaryRow";
import { BottomActionBar } from "@/components/shell/BottomActionBar";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { getApplication } from "@/lib/applicationStore";
import { translate } from "@/lib/i18n/dictionaries";
import { useLanguage } from "@/lib/LanguageContext";
import { getService, serviceKeys, type Service } from "@/lib/services";
import { loadPendingFields } from "@/lib/verificationStore";

type Values = Record<string, string>;

type PdfState =
  | { status: "loading" }
  | { status: "empty" }
  | { status: "error" }
  | { status: "ready"; url: string; handwritten: string[]; values: Values };

/** Details for the practice copy: the service form if filled in, else the confirmed document fields. */
function collectValues(service: Service): Values {
  const application = getApplication();
  const fromForm = application.serviceId === service.id ? application.fields : {};
  const pending = loadPendingFields();
  const values: Values = {};
  for (const field of service.fields) {
    const typed = (fromForm[field.key] ?? "").trim();
    const fromDocument = field.key === "fullName" ? pending?.name.value : field.key === "dob" ? pending?.dob.value : null;
    values[field.key] = typed || (fromDocument ?? "").trim();
  }
  return values;
}

function PrefillView({ service }: { service: Service }) {
  const { t, tEn } = useLanguage();
  const keys = serviceKeys(service.id);
  const [state, setState] = useState<PdfState>({ status: "loading" });
  const urlRef = useRef<string | null>(null);

  const build = useCallback(async () => {
    setState({ status: "loading" });
    const values = collectValues(service);
    if (Object.values(values).every((value) => value === "")) {
      setState({ status: "empty" });
      return;
    }
    try {
      const { buildPrefillPdf } = await import("@/lib/prefill");
      const result = await buildPrefillPdf({
        serviceTitle: translate("en", keys.name),
        preparedOn: new Date().toLocaleDateString("en-IN", { day: "numeric", month: "long", year: "numeric" }),
        fields: service.fields.map((field) => ({ label: translate("en", field.labelKey), value: values[field.key] ?? "" })),
      });
      const blob = new Blob([result.bytes.slice().buffer], { type: "application/pdf" });
      const url = URL.createObjectURL(blob);
      if (urlRef.current) URL.revokeObjectURL(urlRef.current);
      urlRef.current = url;
      setState({ status: "ready", url, handwritten: result.handwritten, values });
    } catch {
      setState({ status: "error" });
    }
  }, [service, keys.name]);

  // Storage is read after mount (no hydration mismatch); the blob URL is freed on leave.
  useEffect(() => {
    void build();
  }, [build]);
  useEffect(
    () => () => {
      if (urlRef.current) URL.revokeObjectURL(urlRef.current);
      urlRef.current = null;
    },
    [],
  );

  const header = (
    <PageHeader
      back={{ href: `/services/${service.id}`, label: t(keys.name) }}
      eyebrow={
        <>
          <FlaskConical aria-hidden className="size-4" />
          {t("demo.tag")}
        </>
      }
      title={t("prefill.title")}
      english={tEn("prefill.title")}
      lead={t("prefill.lead")}
    />
  );

  if (state.status === "loading") {
    return (
      <div className="page max-w-[800px]">
        {header}
        <SkeletonCard lines={4} />
        <p className="sr-only" role="status">
          {t("prefill.making")}
        </p>
      </div>
    );
  }
  if (state.status === "empty") {
    return (
      <div className="page max-w-[800px]">
        {header}
        <EmptyState
          icon={FileText}
          title={t("prefill.empty.title")}
          body={t("prefill.empty.body")}
          action={
            <Button asChild variant="secondary">
              <Link href={`/services/${service.id}`}>{t(keys.name)}</Link>
            </Button>
          }
        />
      </div>
    );
  }
  if (state.status === "error") {
    return (
      <div className="page max-w-[800px]">
        {header}
        <ErrorState body={t("prefill.error")} onRetry={() => void build()} />
      </div>
    );
  }

  const fileName = `enigmadoc-specimen-${service.id}.pdf`;
  return (
    <div className="page max-w-[800px]">
      {header}
      <div className="flex flex-col gap-6">
        <DemoNotice title={t("prefill.notice")}>{t("ack.disclaimer")}</DemoNotice>

        <Card className="flex flex-col gap-2 p-4 md:p-6">
          <h2 className="type-h3 text-ink">{t("prefill.fields")}</h2>
          <dl>
            {service.fields.map((field) => (
              <SummaryRow key={field.key} label={t(field.labelKey)} value={state.values[field.key] || t("prefill.blank")} />
            ))}
          </dl>
        </Card>

        {state.handwritten.length > 0 ? (
          <p className="flex items-start gap-2 rounded-card border border-accent-line bg-accent-soft p-4 text-small text-accent-ink">
            <PenLine aria-hidden className="mt-0.5 size-5 shrink-0" />
            {t("prefill.handwrite", {
              list: service.fields
                .filter((field) => state.handwritten.includes(translate("en", field.labelKey)))
                .map((field) => t(field.labelKey))
                .join(", "),
            })}
          </p>
        ) : null}

        <figure className="hidden flex-col gap-2 md:flex">
          <iframe title={t("prefill.preview")} src={state.url} className="h-[720px] w-full rounded-card border border-line bg-surface-2" />
          <figcaption className="text-caption text-muted">{t("prefill.preview")}</figcaption>
        </figure>

        <BottomActionBar>
          <Button asChild className="flex-1 md:flex-none">
            <a href={state.url} download={fileName}>
              <Download aria-hidden />
              {t("prefill.download")}
            </a>
          </Button>
        </BottomActionBar>
      </div>
    </div>
  );
}

export default function PrefillPage() {
  const params = useParams<{ serviceId: string }>();
  const { t } = useLanguage();
  const service = getService(params.serviceId);
  return (
    <FeatureGate feature="pdf_prefill">
      {service ? (
        <PrefillView service={service} />
      ) : (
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
      )}
    </FeatureGate>
  );
}
