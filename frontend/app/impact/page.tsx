"use client";

import {
  ArrowDown,
  ArrowRight,
  BookOpenCheck,
  ClipboardCheck,
  Gauge,
  Lock,
  MessageSquareHeart,
  ScanText,
  ShieldCheck,
  type LucideIcon,
} from "lucide-react";
import { Fragment, useCallback, useEffect, useState, type ReactNode } from "react";

import { DemoNotice } from "@/components/common/DemoNotice";
import { FeatureGate } from "@/components/common/FeatureGate";
import { IconTile } from "@/components/common/IconTile";
import { PageHeader } from "@/components/common/PageHeader";
import { ErrorState, SkeletonCard } from "@/components/common/States";
import { Card } from "@/components/ui/card";
import {
  ApiError,
  getFeedbackSummary,
  getImpact,
  type FeedbackSummary,
  type ImpactResponse,
  type OcrEvaluation,
  type RagEvaluation,
} from "@/lib/api";
import { LOCALE_TAGS, NATIVE_LANGUAGE_NAMES, type Lang, type TranslationKey } from "@/lib/i18n/dictionaries";
import { useLanguage } from "@/lib/LanguageContext";

type FeedbackState = { kind: "ok"; summary: FeedbackSummary } | { kind: "off" } | { kind: "error" };

const FLOW: Array<{ icon: LucideIcon; key: "read" | "check" | "answer" | "prepare" }> = [
  { icon: ScanText, key: "read" },
  { icon: ShieldCheck, key: "check" },
  { icon: BookOpenCheck, key: "answer" },
  { icon: ClipboardCheck, key: "prepare" },
];

const PRIVACY: TranslationKey[] = ["impact.privacy.1", "impact.privacy.2", "impact.privacy.3", "impact.privacy.4", "impact.privacy.5"];

function useFormat() {
  const { lang } = useLanguage();
  const locale = LOCALE_TAGS[lang];
  // One decimal place, never rounded to a whole number: 89.8% stays 89.8%.
  const percent = (value: number | null) =>
    value === null ? "–" : new Intl.NumberFormat(locale, { style: "percent", maximumFractionDigits: 1 }).format(value);
  const number = (value: number | null) => (value === null ? "–" : new Intl.NumberFormat(locale).format(value));
  const ms = (value: number | null) => (value === null ? "–" : `${new Intl.NumberFormat(locale).format(Math.round(value))} ms`);
  const date = (iso: string) => new Date(`${iso}T00:00:00`).toLocaleDateString(locale, { day: "numeric", month: "long", year: "numeric" });
  return { percent, number, ms, date };
}

function SectionCard({ icon, title, children }: { icon: LucideIcon; title: string; children: ReactNode }) {
  return (
    <Card className="flex flex-col gap-5 p-4 md:p-6">
      <div className="flex items-center gap-3">
        <IconTile icon={icon} />
        <h2 className="type-h3 text-ink">{title}</h2>
      </div>
      {children}
    </Card>
  );
}

function DataTable({ head, rows }: { head: string[]; rows: Array<{ key: string; label: ReactNode; cells: string[] }> }) {
  return (
    <div className="-mx-4 overflow-x-auto px-4 md:mx-0 md:px-0">
      <table className="w-full min-w-[520px] border-collapse text-left text-small tabular-nums">
        <thead>
          <tr className="border-b border-line-strong text-muted">
            {head.map((cell, index) => (
              <th key={cell} scope="col" className={index === 0 ? "py-2 pr-3 font-semibold" : "px-3 py-2 text-right font-semibold"}>
                {cell}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={row.key} className="border-b border-line last:border-0">
              <th scope="row" className="py-2.5 pr-3 font-semibold text-ink">
                {row.label}
              </th>
              {row.cells.map((cell, index) => (
                <td key={index} className="px-3 py-2.5 text-right text-ink">
                  {cell}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function LanguageLabel({ code }: { code: string }) {
  const { t } = useLanguage();
  if (code === "all") return <>{t("impact.lang.all")}</>;
  const name = NATIVE_LANGUAGE_NAMES[code as Lang];
  return name ? <span lang={code}>{name}</span> : <>{code}</>;
}

function HowItWorks() {
  const { t } = useLanguage();
  return (
    <SectionCard icon={Gauge} title={t("impact.how.title")}>
      <ol className="flex flex-col items-stretch gap-2 md:flex-row md:items-start md:gap-0">
        {FLOW.map(({ icon, key }, index) => (
          <Fragment key={key}>
            <li className="flex flex-1 items-start gap-3 rounded-btn border border-line bg-surface-2 p-4 md:flex-col">
              <IconTile icon={icon} />
              <div className="flex flex-col gap-1">
                <p className="font-bold text-ink">{t(`impact.how.${key}.title`)}</p>
                <p className="text-small text-muted">{t(`impact.how.${key}.body`)}</p>
              </div>
            </li>
            {index < FLOW.length - 1 ? (
              <li aria-hidden className="flex justify-center text-muted md:self-center md:px-1">
                <ArrowDown className="size-5 md:hidden" strokeWidth={1.75} />
                <ArrowRight className="hidden size-5 md:block" strokeWidth={1.75} />
              </li>
            ) : null}
          </Fragment>
        ))}
      </ol>
    </SectionCard>
  );
}

function Privacy() {
  const { t } = useLanguage();
  return (
    <SectionCard icon={Lock} title={t("impact.privacy.title")}>
      <ul className="flex flex-col gap-3">
        {PRIVACY.map((key) => (
          <li key={key} className="flex items-start gap-3">
            <ShieldCheck aria-hidden className="mt-1 size-5 shrink-0 text-primary" strokeWidth={1.75} />
            <span className="text-ink">{t(key)}</span>
          </li>
        ))}
      </ul>
    </SectionCard>
  );
}

function AnswerResults({ rag }: { rag: RagEvaluation | null }) {
  const { t } = useLanguage();
  const f = useFormat();
  if (!rag) {
    return (
      <SectionCard icon={BookOpenCheck} title={t("impact.answers.title")}>
        <p className="text-muted">{t("impact.noResults")}</p>
      </SectionCard>
    );
  }
  const denseAll = rag.dense.find((s) => s.language === "all");
  const blendedAll = rag.blended.find((s) => s.language === "all");
  const answersAll = rag.answers.find((s) => s.language === "all");
  const refusedEarly = blendedAll?.correct_refusal ?? null;
  return (
    <SectionCard icon={BookOpenCheck} title={t("impact.answers.title")}>
      <p className="text-small text-muted">
        {t("impact.answers.meta", {
          date: f.date(rag.date),
          n: rag.n_questions,
          answerable: rag.n_answerable,
          unanswerable: rag.n_unanswerable,
          chunks: f.number(rag.index_chunks),
        })}
      </p>
      <DataTable
        head={[t("impact.col.language"), t("impact.col.questions"), t("impact.col.hit1"), t("impact.col.hit5"), t("impact.col.searchTime")]}
        rows={rag.blended.map((s) => ({
          key: s.language,
          label: <LanguageLabel code={s.language} />,
          cells: [f.number(s.n), f.percent(s.hit_at_1), f.percent(s.hit_at_5), f.ms(s.latency_ms_median)],
        }))}
      />
      {denseAll && blendedAll ? (
        <p className="text-ink">
          {t("impact.answers.blend", { blended: f.percent(blendedAll.hit_at_5), dense: f.percent(denseAll.hit_at_5) })}
        </p>
      ) : null}
      {answersAll && answersAll.n_sent > 0 ? (
        <div className="flex flex-col gap-2 rounded-btn border border-primary-line bg-primary-soft p-4">
          <p className="font-bold text-ink">{t("impact.answers.liveTitle", { n: answersAll.n_sent })}</p>
          <p className="text-ink">
            {t("impact.answers.live", {
              keyFact: f.percent(answersAll.key_fact_match),
              refusal: f.percent(answersAll.correct_refusal),
              time: f.ms(answersAll.latency_ms_median),
            })}
          </p>
          <p className="text-small text-muted">{t("impact.answers.subset")}</p>
        </div>
      ) : null}
      <p className="text-small text-muted">
        {t("impact.answers.refusalNote", { n: rag.n_unanswerable, early: f.percent(refusedEarly) })}
      </p>
    </SectionCard>
  );
}

const OCR_ROWS: Array<{ slice: string; key: TranslationKey }> = [
  { slice: "all", key: "impact.cond.all" },
  { slice: "condition:clean", key: "impact.cond.clean" },
  { slice: "condition:rotated", key: "impact.cond.rotated" },
  { slice: "condition:blurred", key: "impact.cond.blurred" },
  { slice: "condition:dark", key: "impact.cond.dark" },
];

function OcrResults({ ocr }: { ocr: OcrEvaluation | null }) {
  const { t } = useLanguage();
  const f = useFormat();
  if (!ocr) {
    return (
      <SectionCard icon={ScanText} title={t("impact.ocr.title")}>
        <p className="text-muted">{t("impact.noResults")}</p>
      </SectionCard>
    );
  }
  const all = ocr.scores.find((s) => s.slice === "all");
  const missingIndic = !ocr.tesseract_installed_langs.includes("hin") || !ocr.tesseract_installed_langs.includes("guj");
  return (
    <SectionCard icon={ScanText} title={t("impact.ocr.title")}>
      <p className="text-small text-muted">{t("impact.ocr.meta", { date: f.date(ocr.date), n: ocr.n_cards, provider: ocr.provider })}</p>
      <DataTable
        head={[t("impact.col.cards"), t("impact.col.name"), t("impact.col.dob"), t("impact.col.gender"), t("impact.col.id"), t("impact.col.allRight")]}
        rows={OCR_ROWS.flatMap(({ slice, key }) => {
          const s = ocr.scores.find((score) => score.slice === slice);
          return s
            ? [{
                key: slice,
                label: `${t(key)} (${f.number(s.cards)})`,
                cells: [f.percent(s.name), f.percent(s.dob), f.percent(s.gender), f.percent(s.id_last4), f.percent(s.all_fields)],
              }]
            : [];
        })}
      />
      {all ? <p className="text-ink">{t("impact.ocr.flagged", { wrong: all.wrong_values, unflagged: all.wrong_not_flagged })}</p> : null}
      <p className="text-small text-muted">{t("impact.ocr.note")}</p>
      {missingIndic ? <p className="text-small text-muted">{t("impact.ocr.langsNote")}</p> : null}
    </SectionCard>
  );
}

function Feedback({ state }: { state: FeedbackState }) {
  const { t } = useLanguage();
  const f = useFormat();
  return (
    <SectionCard icon={MessageSquareHeart} title={t("impact.feedback.title")}>
      {state.kind === "off" ? (
        <p className="text-muted">{t("impact.feedback.off")}</p>
      ) : state.kind === "error" ? (
        <p className="text-muted">{t("state.errorBody")}</p>
      ) : state.summary.total === 0 ? (
        <p className="text-muted">{t("impact.feedback.empty")}</p>
      ) : (
        <p className="text-ink">
          {t("impact.feedback.body", {
            total: f.number(state.summary.total),
            helpful: f.number(state.summary.helpful),
            notHelpful: f.number(state.summary.not_helpful),
          })}
        </p>
      )}
      {state.kind === "ok" ? <p className="text-small text-muted">{t("impact.feedback.note")}</p> : null}
    </SectionCard>
  );
}

function SystemStatus({ system }: { system: ImpactResponse["system"] }) {
  const { t } = useLanguage();
  const f = useFormat();
  const rows: Array<{ key: TranslationKey; value: string }> = [
    { key: "impact.status.mode", value: `${system.profile} · ${system.preset}` },
    { key: "impact.status.answers", value: system.llm_chain.join(" → ") },
    { key: "impact.status.search", value: `${system.retrieval} · ${f.number(system.index_size)}` },
    { key: "impact.status.reader", value: system.ocr.join(" → ") || "–" },
    { key: "impact.status.languages", value: system.translation },
    { key: "impact.status.voice", value: system.speech },
  ];
  return (
    <SectionCard icon={Gauge} title={t("impact.status.title")}>
      <dl className="grid gap-x-6 gap-y-3 sm:grid-cols-[auto_1fr]">
        {rows.map((row) => (
          <div key={row.key} className="contents">
            <dt className="text-small font-semibold text-muted">{t(row.key)}</dt>
            <dd className="break-words font-mono text-small text-ink" lang="en">
              {row.value}
            </dd>
          </div>
        ))}
      </dl>
      <p className="text-small text-muted">{t("impact.status.note")}</p>
    </SectionCard>
  );
}

function Impact() {
  const { t, tEn } = useLanguage();
  const [data, setData] = useState<ImpactResponse | null>(null);
  const [feedback, setFeedback] = useState<FeedbackState | null>(null);
  const [failed, setFailed] = useState(false);
  const [attempt, setAttempt] = useState(0);
  const retry = useCallback(() => {
    setFailed(false);
    setData(null);
    setAttempt((n) => n + 1);
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    getImpact(controller.signal)
      .then(setData)
      .catch(() => {
        if (!controller.signal.aborted) setFailed(true);
      });
    getFeedbackSummary(controller.signal)
      .then((summary) => setFeedback({ kind: "ok", summary }))
      .catch((error: unknown) => {
        if (controller.signal.aborted) return;
        setFeedback(error instanceof ApiError && error.status === 404 ? { kind: "off" } : { kind: "error" });
      });
    return () => controller.abort();
  }, [attempt]);

  return (
    <div className="page max-w-[880px]">
      <PageHeader title={t("impact.title")} english={tEn("impact.title")} lead={t("impact.lead")} />
      <div className="flex flex-col gap-6">
        <DemoNotice title={t("demo.tag")}>{t("impact.notice")}</DemoNotice>
        <HowItWorks />
        <Privacy />
        {failed ? (
          <ErrorState onRetry={retry} />
        ) : data === null ? (
          <>
            <SkeletonCard lines={5} />
            <SkeletonCard lines={4} />
          </>
        ) : (
          <>
            <AnswerResults rag={data.rag} />
            <OcrResults ocr={data.ocr} />
            {feedback ? <Feedback state={feedback} /> : <SkeletonCard lines={1} />}
            <SystemStatus system={data.system} />
          </>
        )}
      </div>
    </div>
  );
}

export default function ImpactPage() {
  return (
    <FeatureGate feature="impact">
      <Impact />
    </FeatureGate>
  );
}
