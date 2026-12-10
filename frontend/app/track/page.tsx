"use client";

import { Check, ClipboardList, FlaskConical, Trash2 } from "lucide-react";
import Link from "next/link";
import { useEffect, useState, type CSSProperties } from "react";

import { DemoNotice } from "@/components/common/DemoNotice";
import { FeatureGate } from "@/components/common/FeatureGate";
import { IconTile } from "@/components/common/IconTile";
import { PageHeader } from "@/components/common/PageHeader";
import { EmptyState, SkeletonCard } from "@/components/common/States";
import { SERVICE_ICONS } from "@/components/home/ServiceIcon";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { LOCALE_TAGS } from "@/lib/i18n/dictionaries";
import { useLanguage } from "@/lib/LanguageContext";
import { getService, serviceKeys } from "@/lib/services";
import {
  currentStep,
  loadTracker,
  removeApplication,
  saveTracker,
  setStep,
  TRACKER_STEPS,
  type TrackedApplication,
  type TrackerStep,
} from "@/lib/tracker";
import { cn } from "@/lib/utils";

function Timeline({
  item,
  onChange,
}: {
  item: TrackedApplication;
  onChange: (step: TrackerStep, done: boolean) => void;
}) {
  const { t, lang } = useLanguage();
  const next = currentStep(item);
  const format = (iso: string) => new Date(iso).toLocaleDateString(LOCALE_TAGS[lang], { day: "numeric", month: "long", year: "numeric" });

  return (
    <ol className="flex flex-col">
      {TRACKER_STEPS.map((step, index) => {
        const doneAt = item.steps[step];
        const isNext = step === next;
        const last = index === TRACKER_STEPS.length - 1;
        return (
          <li key={step} className="relative flex gap-3 pb-5 last:pb-0">
            {!last ? (
              <span aria-hidden className={cn("absolute left-4 top-9 h-[calc(100%-2.25rem)] w-0.5", doneAt ? "bg-primary" : "bg-line")} />
            ) : null}
            <span
              aria-hidden
              className={cn(
                "relative grid size-8 shrink-0 place-items-center rounded-full border-2",
                doneAt ? "border-primary bg-primary text-white" : isNext ? "border-primary bg-surface" : "border-line-strong bg-surface",
              )}
            >
              {doneAt ? <Check className="size-[18px]" strokeWidth={2.25} /> : isNext ? <span className="size-2.5 rounded-full bg-accent" /> : null}
            </span>
            <div className="flex min-w-0 flex-1 flex-col gap-1 pt-0.5">
              <p className={cn("font-semibold", doneAt || isNext ? "text-ink" : "text-muted")}>{t(`track.step.${step}`)}</p>
              {doneAt ? <p className="text-small text-muted">{t("track.doneOn", { date: format(doneAt) })}</p> : null}
              {step !== "prepared" && (doneAt || isNext) ? (
                <div>
                  <Button
                    size="sm"
                    variant={doneAt ? "ghost" : "soft"}
                    onClick={() => onChange(step, !doneAt)}
                    aria-label={`${doneAt ? t("track.undo") : t("track.markDone")}: ${t(`track.step.${step}`)}`}
                  >
                    {doneAt ? t("track.undo") : t("track.markDone")}
                  </Button>
                </div>
              ) : null}
            </div>
          </li>
        );
      })}
    </ol>
  );
}

function Tracker() {
  const { t, tEn, lang } = useLanguage();
  const [list, setList] = useState<TrackedApplication[] | null>(null);

  // localStorage is read after mount so the server and first client render match.
  useEffect(() => setList(loadTracker()), []);

  function update(next: TrackedApplication[]) {
    saveTracker(next);
    setList(next);
  }

  const header = (
    <PageHeader
      eyebrow={
        <>
          <FlaskConical aria-hidden className="size-4" />
          {t("demo.tag")}
        </>
      }
      title={t("track.title")}
      english={tEn("track.title")}
      lead={t("track.lead")}
    />
  );

  return (
    <div className="page max-w-[720px]">
      {header}
      <div className="flex flex-col gap-6">
        <DemoNotice title={t("demo.tag")}>{t("track.notice")}</DemoNotice>
        {list === null ? (
          <SkeletonCard lines={4} />
        ) : list.length === 0 ? (
          <EmptyState
            icon={ClipboardList}
            title={t("track.empty.title")}
            body={t("track.empty.body")}
            action={
              <Button asChild variant="secondary">
                <Link href="/#services">{t("actions.chooseService")}</Link>
              </Button>
            }
          />
        ) : (
          <ul className="flex flex-col gap-4">
            {list.map((item, index) => {
              const service = getService(item.serviceId);
              const next = currentStep(item);
              const started = new Date(item.createdAt).toLocaleDateString(LOCALE_TAGS[lang], { day: "numeric", month: "long", year: "numeric" });
              return (
                <li key={item.ref} className="enter" style={{ "--i": index } as CSSProperties}>
                  <Card className="flex flex-col gap-5 p-4 md:p-6">
                    <div className="flex items-start gap-3">
                      {service ? <IconTile icon={SERVICE_ICONS[service.icon]} /> : <IconTile icon={ClipboardList} />}
                      <div className="min-w-0 flex-1">
                        <h2 className="type-h3 text-ink">{service ? t(serviceKeys(service.id).name) : item.serviceId}</h2>
                        <p className="text-small text-muted">
                          <span className="font-mono">{t("track.ref", { ref: item.ref })}</span> · {t("track.started", { date: started })}
                        </p>
                        <p className="mt-1 text-small font-semibold text-primary">
                          {next ? t("track.next", { step: t(`track.step.${next}`) }) : t("track.allDone")}
                        </p>
                      </div>
                    </div>
                    <Timeline item={item} onChange={(step, done) => update(setStep(list, item.ref, step, done, new Date()))} />
                    <div className="border-t border-line pt-3">
                      <Button variant="ghost" size="sm" onClick={() => update(removeApplication(list, item.ref))}>
                        <Trash2 aria-hidden />
                        {t("track.remove")}
                      </Button>
                    </div>
                  </Card>
                </li>
              );
            })}
          </ul>
        )}
      </div>
    </div>
  );
}

export default function TrackPage() {
  return (
    <FeatureGate feature="tracker">
      <Tracker />
    </FeatureGate>
  );
}
