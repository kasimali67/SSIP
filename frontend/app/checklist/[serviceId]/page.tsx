"use client";

import { Check, FileText, Printer, SearchX, Share2 } from "lucide-react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState, type CSSProperties } from "react";

import { FeatureGate } from "@/components/common/FeatureGate";
import { PageHeader } from "@/components/common/PageHeader";
import { EmptyState } from "@/components/common/States";
import { BottomActionBar } from "@/components/shell/BottomActionBar";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { CHECKLISTS, loadTicks, saveTicks, whatsappShareUrl, type ChecklistItem } from "@/lib/checklists";
import { useLanguage } from "@/lib/LanguageContext";
import { getService, serviceKeys, type ServiceId } from "@/lib/services";
import { cn } from "@/lib/utils";
import { loadPendingFields } from "@/lib/verificationStore";

function ItemRow({
  item,
  checked,
  fromPhoto,
  onToggle,
  optional = false,
}: {
  item: ChecklistItem;
  checked: boolean;
  fromPhoto: boolean;
  onToggle: () => void;
  optional?: boolean;
}) {
  const { t, lang } = useLanguage();
  const inputId = `item-${item.id}`;
  return (
    <li>
      <label
        htmlFor={inputId}
        className={cn(
          "flex min-h-12 cursor-pointer items-start gap-3 rounded-card border p-4 transition-colors duration-150 ease-civic",
          checked ? "border-primary-line bg-primary-soft" : "border-line bg-surface hover:bg-surface-2",
          fromPhoto && "cursor-default",
        )}
      >
        <input
          id={inputId}
          type="checkbox"
          checked={checked}
          disabled={fromPhoto}
          onChange={onToggle}
          className="peer sr-only"
        />
        <span
          aria-hidden
          className={cn(
            "mt-0.5 grid size-8 shrink-0 place-items-center rounded-full border-2 peer-focus-visible:outline peer-focus-visible:outline-[3px] peer-focus-visible:outline-offset-2 peer-focus-visible:outline-primary",
            checked ? "border-primary bg-primary text-white" : "border-line-strong bg-surface",
          )}
        >
          {checked ? <Check className="size-[18px]" strokeWidth={2.25} /> : optional ? null : <span className="size-2.5 rounded-full bg-accent" />}
        </span>
        <span className="min-w-0 flex-1">
          <span lang={lang} className="block font-semibold text-ink">
            {item.title[lang]}
          </span>
          {item.accepts ? (
            <span lang={lang} className="mt-0.5 block text-small text-muted">
              {t("checklist.accepts", { list: item.accepts[lang] })}
            </span>
          ) : null}
          {fromPhoto ? <span className="mt-1 block text-small font-semibold text-primary">{t("checklist.fromPhoto")}</span> : null}
        </span>
        {checked || !optional ? (
          <span
            className={cn(
              "shrink-0 rounded-full px-2.5 py-0.5 text-caption font-semibold",
              checked ? "bg-surface text-primary" : "bg-accent-soft text-accent-ink",
            )}
          >
            {checked ? t("checklist.ready") : t("checklist.needed")}
          </span>
        ) : null}
      </label>
    </li>
  );
}

function ChecklistView({ serviceId }: { serviceId: ServiceId }) {
  const { t, tEn, lang } = useLanguage();
  const checklist = CHECKLISTS[serviceId];
  const keys = serviceKeys(serviceId);
  const [ticks, setTicks] = useState<string[]>([]);
  const [hasIdentityPhoto, setHasIdentityPhoto] = useState(false);

  // Storage is read after mount so the server and first client render match.
  useEffect(() => {
    setTicks(loadTicks(serviceId));
    const pending = loadPendingFields();
    setHasIdentityPhoto(Boolean(pending?.name.value));
  }, [serviceId]);

  const isFromPhoto = (item: ChecklistItem) => Boolean(item.fromIdentityPhoto) && hasIdentityPhoto;
  const isChecked = (item: ChecklistItem) => isFromPhoto(item) || ticks.includes(item.id);
  const done = checklist.required.filter(isChecked).length;
  const total = checklist.required.length;

  function toggle(itemId: string) {
    setTicks((current) => {
      const next = current.includes(itemId) ? current.filter((id) => id !== itemId) : [...current, itemId];
      saveTicks(serviceId, next);
      return next;
    });
  }

  const serviceName = t(keys.name);
  const shareLines = [
    t("checklist.share.heading", { service: serviceName }),
    "",
    ...checklist.required.map((item) => `${isChecked(item) ? "✅" : "⬜"} ${item.title[lang]}${item.accepts ? ` (${item.accepts[lang]})` : ""}`),
    ...(checklist.optional.length > 0
      ? ["", `${t("checklist.optional")}:`, ...checklist.optional.map((item) => `${isChecked(item) ? "✅" : "▫️"} ${item.title[lang]}`)]
      : []),
    "",
    t("checklist.share.footer"),
  ];

  const actions = (
    <>
      <Button variant="secondary" onClick={() => window.print()} aria-label={t("checklist.print")}>
        <Printer aria-hidden />
        <span className="max-md:hidden">{t("checklist.print")}</span>
      </Button>
      <Button asChild className="flex-1 md:flex-none">
        <a href={whatsappShareUrl(shareLines)} target="_blank" rel="noopener noreferrer">
          <Share2 aria-hidden />
          {t("checklist.share")}
        </a>
      </Button>
    </>
  );

  return (
    <div className="page max-w-[800px]">
      <PageHeader
        back={{ href: `/services/${serviceId}`, label: serviceName }}
        title={t("checklist.title")}
        english={tEn("checklist.title")}
        lead={t("checklist.lead", { service: serviceName })}
      />

      <div className="flex flex-col gap-6">
        <Card className="enter flex flex-col gap-3 p-4 md:p-6">
          <p className="text-body font-bold text-ink" aria-live="polite">
            {t("checklist.progress", { done, total })}
          </p>
          <div
            role="progressbar"
            aria-valuemin={0}
            aria-valuemax={total}
            aria-valuenow={done}
            aria-label={t("checklist.progress", { done, total })}
            className="h-2.5 overflow-hidden rounded-full bg-surface-2"
          >
            <div className="h-full rounded-full bg-primary transition-[width] duration-200 ease-civic" style={{ width: `${(done / total) * 100}%` }} />
          </div>
        </Card>

        <section aria-labelledby="required-title" className="enter flex flex-col gap-3" style={{ "--i": 1 } as CSSProperties}>
          <h2 id="required-title" className="type-h3 text-ink">
            {t("checklist.required")}
          </h2>
          <ul className="flex flex-col gap-2">
            {checklist.required.map((item) => (
              <ItemRow key={item.id} item={item} checked={isChecked(item)} fromPhoto={isFromPhoto(item)} onToggle={() => toggle(item.id)} />
            ))}
          </ul>
        </section>

        {checklist.optional.length > 0 ? (
          <section aria-labelledby="optional-title" className="enter flex flex-col gap-3" style={{ "--i": 2 } as CSSProperties}>
            <h2 id="optional-title" className="type-h3 text-ink">
              {t("checklist.optional")}
            </h2>
            <ul className="flex flex-col gap-2">
              {checklist.optional.map((item) => (
                <ItemRow key={item.id} item={item} checked={isChecked(item)} fromPhoto={false} optional onToggle={() => toggle(item.id)} />
              ))}
            </ul>
          </section>
        ) : null}

        <div className="flex items-start gap-2 text-small text-muted">
          <FileText aria-hidden className="mt-0.5 size-5 shrink-0" />
          <div className="min-w-0">
            <p>{t("checklist.source")}</p>
            <ul className="mt-1 flex flex-col gap-1">
              {checklist.sources.map((source) => (
                <li key={source.url}>
                  <a
                    href={source.url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="inline-flex min-h-12 items-center break-words font-semibold text-primary underline underline-offset-2"
                  >
                    {source.title}
                  </a>
                </li>
              ))}
            </ul>
          </div>
        </div>

        <BottomActionBar>{actions}</BottomActionBar>
      </div>
    </div>
  );
}

export default function ChecklistPage() {
  const params = useParams<{ serviceId: string }>();
  const { t } = useLanguage();
  const service = getService(params.serviceId);

  return (
    <FeatureGate feature="checklist">
      {service ? (
        <ChecklistView serviceId={service.id} />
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
