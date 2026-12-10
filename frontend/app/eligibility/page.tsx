"use client";

import { ArrowLeft, ArrowRight, Check, ExternalLink, FileText, ListChecks, Lock, RotateCcw } from "lucide-react";
import Link from "next/link";
import { useState, type CSSProperties } from "react";

import { FeatureGate } from "@/components/common/FeatureGate";
import { IconTile } from "@/components/common/IconTile";
import { PageHeader } from "@/components/common/PageHeader";
import { EmptyState } from "@/components/common/States";
import { SERVICE_ICONS } from "@/components/home/ServiceIcon";
import { BottomActionBar } from "@/components/shell/BottomActionBar";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { CHECKLISTS } from "@/lib/checklists";
import {
  AGE_OPTIONS,
  ELIGIBILITY_SOURCES,
  EMPTY_ANSWERS,
  evaluateEligibility,
  HELD_OPTIONS,
  QUESTION_ORDER,
  YES_NO_OPTIONS,
  type EligibilityAnswers,
  type EligibilityMatch,
  type HeldDocument,
  type QuestionId,
} from "@/lib/eligibility";
import { useFeature } from "@/lib/features";
import type { TranslationKey } from "@/lib/i18n/dictionaries";
import { useLanguage } from "@/lib/LanguageContext";
import { getService, serviceKeys } from "@/lib/services";
import { cn } from "@/lib/utils";

const QUESTION_KEYS: Record<QuestionId, TranslationKey> = {
  age: "elig.q.age",
  gujarat: "elig.q.gujarat",
  has: "elig.q.has",
  moved: "elig.q.moved",
  foodGrain: "elig.q.foodGrain",
};

const KIND_KEYS: Record<EligibilityMatch["kind"], TranslationKey> = {
  apply: "elig.kind.apply",
  update: "elig.kind.update",
  renew: "elig.kind.renew",
};

function OptionRow({
  name,
  type,
  checked,
  label,
  onChange,
}: {
  name: string;
  type: "radio" | "checkbox";
  checked: boolean;
  label: string;
  onChange: () => void;
}) {
  const id = `${name}-${label}`;
  return (
    <li>
      <label
        htmlFor={id}
        className={cn(
          "flex min-h-14 cursor-pointer items-center gap-3 rounded-card border px-4 py-3 transition-colors duration-150 ease-civic",
          checked ? "border-primary bg-primary-soft" : "border-line bg-surface hover:bg-surface-2",
        )}
      >
        <input id={id} name={name} type={type} checked={checked} onChange={onChange} className="peer sr-only" />
        <span
          aria-hidden
          className={cn(
            "grid size-7 shrink-0 place-items-center border-2 peer-focus-visible:outline peer-focus-visible:outline-[3px] peer-focus-visible:outline-offset-2 peer-focus-visible:outline-primary",
            type === "radio" ? "rounded-full" : "rounded-mark",
            checked ? "border-primary bg-primary text-white" : "border-line-strong bg-surface",
          )}
        >
          {checked ? <Check className="size-4" strokeWidth={2.25} /> : null}
        </span>
        <span className="text-body font-semibold text-ink">{label}</span>
      </label>
    </li>
  );
}

function Question({
  id,
  answers,
  onChange,
}: {
  id: QuestionId;
  answers: EligibilityAnswers;
  onChange: (next: EligibilityAnswers) => void;
}) {
  const { t } = useLanguage();

  if (id === "has") {
    const held = answers.has ?? [];
    const toggle = (doc: HeldDocument) =>
      onChange({ ...answers, has: held.includes(doc) ? held.filter((item) => item !== doc) : [...held, doc] });
    return (
      <fieldset className="flex flex-col gap-3">
        <legend className="type-h3 text-ink">{t(QUESTION_KEYS.has)}</legend>
        <p className="text-small text-muted">{t("elig.q.hasHint")}</p>
        <ul className="mt-1 flex flex-col gap-2">
          {HELD_OPTIONS.map((doc) => (
            <OptionRow key={doc} name="has" type="checkbox" checked={held.includes(doc)} label={t(`elig.has.${doc}`)} onChange={() => toggle(doc)} />
          ))}
          <OptionRow
            name="has"
            type="checkbox"
            checked={answers.has !== null && held.length === 0}
            label={t("elig.has.none")}
            onChange={() => onChange({ ...answers, has: [] })}
          />
        </ul>
      </fieldset>
    );
  }

  const options: readonly string[] = id === "age" ? AGE_OPTIONS : YES_NO_OPTIONS;
  const labelFor = (option: string): string => (id === "age" ? t(`elig.age.${option}` as TranslationKey) : t(`elig.${option}` as TranslationKey));
  return (
    <fieldset className="flex flex-col gap-3">
      <legend className="type-h3 text-ink">{t(QUESTION_KEYS[id])}</legend>
      <ul className="mt-1 flex flex-col gap-2">
        {options.map((option) => (
          <OptionRow
            key={option}
            name={id}
            type="radio"
            checked={answers[id] === option}
            label={labelFor(option)}
            onChange={() => onChange({ ...answers, [id]: option })}
          />
        ))}
      </ul>
    </fieldset>
  );
}

function MatchCard({ match, index }: { match: EligibilityMatch; index: number }) {
  const { t, lang } = useLanguage();
  const checklistOn = useFeature("checklist");
  const service = getService(match.serviceId);
  if (!service) return null;
  const keys = serviceKeys(service.id);
  const source = ELIGIBILITY_SOURCES[service.id];
  const docs = CHECKLISTS[service.id].required;

  return (
    <li className="enter" style={{ "--i": index } as CSSProperties}>
      <Card className="flex flex-col gap-4 p-4 md:p-6">
        <div className="flex items-start gap-3">
          <IconTile icon={SERVICE_ICONS[service.icon]} />
          <div className="min-w-0 flex-1">
            <h3 className="type-h3 text-ink">{t(keys.name)}</h3>
            <span className="mt-1 inline-flex min-h-8 items-center rounded-full bg-primary-soft px-3 text-caption font-semibold text-primary">
              {t(KIND_KEYS[match.kind])}
            </span>
          </div>
        </div>
        <p className="text-body text-ink">{t(`elig.reason.${match.reason}`)}</p>
        <div>
          <p className="text-small font-bold text-ink">{t("elig.docs")}</p>
          <ul className="mt-2 flex flex-col gap-1.5">
            {docs.map((doc) => (
              <li key={doc.id} lang={lang} className="flex items-start gap-2 text-small text-ink">
                <FileText aria-hidden className="mt-0.5 size-5 shrink-0 text-primary" />
                {doc.title[lang]}
              </li>
            ))}
          </ul>
        </div>
        <div className="flex flex-wrap gap-2">
          <Button asChild size="sm">
            <Link href={`/services/${service.id}`}>
              {t("elig.start")}
              <ArrowRight aria-hidden />
            </Link>
          </Button>
          {checklistOn ? (
            <Button asChild size="sm" variant="secondary">
              <Link href={`/checklist/${service.id}`}>
                <ListChecks aria-hidden />
                {t("elig.openChecklist")}
              </Link>
            </Button>
          ) : null}
        </div>
        <p className="flex flex-wrap items-center gap-x-3 gap-y-1 border-t border-line pt-3 text-caption text-muted">
          <span>{t("elig.sourceRule", { file: source.file })}</span>
          <a
            href={source.url}
            target="_blank"
            rel="noopener noreferrer"
            className="inline-flex min-h-12 items-center gap-1 font-semibold text-primary underline-offset-4 hover:underline"
          >
            {t("elig.sourceSite")} <span lang="en">({new URL(source.url).hostname})</span>
            <ExternalLink aria-hidden className="size-4" />
          </a>
        </p>
      </Card>
    </li>
  );
}

function Results({ answers, onRestart }: { answers: EligibilityAnswers; onRestart: () => void }) {
  const { t } = useLanguage();
  const result = evaluateEligibility(answers);
  return (
    <div className="flex flex-col gap-6">
      <div className="flex flex-col gap-2">
        <h2 className="type-h2 text-ink">{t("elig.results.title")}</h2>
        <p className="text-body text-muted">{t("elig.results.lead")}</p>
      </div>
      {result.matches.length > 0 ? (
        <ul className="flex flex-col gap-4">
          {result.matches.map((match, index) => (
            <MatchCard key={match.serviceId} match={match} index={index} />
          ))}
        </ul>
      ) : (
        <EmptyState title={t("elig.results.none")} />
      )}
      {result.notNow.length > 0 ? (
        <section aria-labelledby="not-now" className="flex flex-col gap-2">
          <h2 id="not-now" className="type-h3 text-ink">
            {t("elig.notNow.title")}
          </h2>
          <ul className="flex flex-col gap-2">
            {result.notNow.map((item) => (
              <li key={item.serviceId} className="rounded-card border border-line bg-surface-2 p-4 text-small text-ink">
                <b className="font-bold">{t(serviceKeys(item.serviceId).name)}:</b> {t(`elig.reason.${item.reason}`)}
              </li>
            ))}
          </ul>
        </section>
      ) : null}
      <BottomActionBar>
        <Button variant="secondary" onClick={onRestart} className="max-md:flex-1">
          <RotateCcw aria-hidden />
          {t("elig.restart")}
        </Button>
      </BottomActionBar>
    </div>
  );
}

function EligibilityHelper() {
  const { t, tEn } = useLanguage();
  const [answers, setAnswers] = useState<EligibilityAnswers>(EMPTY_ANSWERS);
  const [step, setStep] = useState(0);
  const total = QUESTION_ORDER.length;
  const done = step >= total;
  const current = QUESTION_ORDER[Math.min(step, total - 1)];
  const answered = answers[current] !== null;

  function restart() {
    setAnswers(EMPTY_ANSWERS);
    setStep(0);
  }

  return (
    <div className="page max-w-[720px]">
      <PageHeader title={t("elig.title")} english={tEn("elig.title")} lead={done ? undefined : t("elig.lead")} />
      {done ? (
        <Results answers={answers} onRestart={restart} />
      ) : (
        <div className="flex flex-col gap-6">
          <div className="flex flex-col gap-2">
            <p className="text-small font-semibold text-muted" aria-live="polite">
              {t("elig.progress", { n: step + 1, total })}
            </p>
            <div
              role="progressbar"
              aria-valuemin={0}
              aria-valuemax={total}
              aria-valuenow={step}
              aria-label={t("elig.progress", { n: step + 1, total })}
              className="h-2.5 overflow-hidden rounded-full bg-surface-2"
            >
              <div className="h-full rounded-full bg-primary transition-[width] duration-200 ease-civic" style={{ width: `${(step / total) * 100}%` }} />
            </div>
          </div>
          <Card key={current} className="enter p-4 md:p-6">
            <Question id={current} answers={answers} onChange={setAnswers} />
          </Card>
          <p className="flex items-start gap-2 text-small text-muted">
            <Lock aria-hidden className="mt-0.5 size-5 shrink-0" />
            {t("elig.privacy")}
          </p>
          <BottomActionBar>
            {step > 0 ? (
              <Button variant="secondary" onClick={() => setStep(step - 1)} aria-label={t("elig.back")}>
                <ArrowLeft aria-hidden />
                <span className="max-md:hidden">{t("elig.back")}</span>
              </Button>
            ) : null}
            <Button disabled={!answered} onClick={() => setStep(step + 1)} className="flex-1 md:flex-none">
              {step === total - 1 ? t("elig.seeResults") : t("elig.next")}
              <ArrowRight aria-hidden />
            </Button>
          </BottomActionBar>
        </div>
      )}
    </div>
  );
}

export default function EligibilityPage() {
  return (
    <FeatureGate feature="eligibility">
      <EligibilityHelper />
    </FeatureGate>
  );
}
