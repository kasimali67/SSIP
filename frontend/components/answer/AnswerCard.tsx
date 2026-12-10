"use client";

import { BookOpenCheck, ExternalLink, FileText, FlaskConical, LifeBuoy, SearchX, Square, Volume2 } from "lucide-react";
import { Fragment, type ReactNode } from "react";

import { FeedbackButtons } from "@/components/answer/FeedbackButtons";
import { IconTile } from "@/components/common/IconTile";
import type { AnswerProvider, RagQueryResponse, SourceRef } from "@/lib/api";
import type { Lang } from "@/lib/i18n/dictionaries";
import { useLanguage } from "@/lib/LanguageContext";
import { useReadAloud } from "@/lib/useReadAloud";
import { cn } from "@/lib/utils";

export interface AnswerData {
  text: string;
  lang: Lang;
  sources: SourceRef[];
  provider: AnswerProvider;
  fallbackUsed: boolean;
  found: boolean;
}

/** Normalise an API answer; older responses carry only source ids. */
export function toAnswerData(response: RagQueryResponse, lang: Lang): AnswerData {
  const sources: SourceRef[] =
    response.source_details && response.source_details.length > 0
      ? response.source_details
      : response.sources.map((id) => ({ id, title: id, url: "" }));
  return {
    text: response.answer,
    lang: response.language ?? lang,
    sources,
    provider: response.provider ?? "unknown",
    fallbackUsed: response.fallback_used ?? false,
    found: response.found ?? true,
  };
}

/**
 * Answer text as React nodes: models sometimes still send Markdown, so "**bold**" becomes
 * <strong> and leading "#" heading marks are dropped. Never uses raw HTML.
 */
export function renderAnswerText(text: string): ReactNode[] {
  return text.split("\n").map((rawLine, lineIndex, lines) => {
    const line = rawLine.replace(/^\s{0,3}#{1,6}\s+/, "");
    const parts = line.split(/(\*\*[^*]+\*\*)/g).map((part, partIndex) =>
      part.startsWith("**") && part.endsWith("**") && part.length > 4 ? (
        <strong key={partIndex} className="font-bold">
          {part.slice(2, -2)}
        </strong>
      ) : (
        part
      ),
    );
    return (
      <Fragment key={lineIndex}>
        {parts}
        {lineIndex < lines.length - 1 ? "\n" : null}
      </Fragment>
    );
  });
}

/** The answer without Markdown marks, for speech. */
export function plainAnswerText(text: string): string {
  return text.replace(/\*\*/g, "").replace(/^\s{0,3}#{1,6}\s+/gm, "");
}

function ProviderTag({ provider, fallbackUsed }: { provider: AnswerProvider; fallbackUsed: boolean }) {
  const { t } = useLanguage();
  if (provider === "saved_demo") {
    return (
      <span className="inline-flex min-h-8 items-center gap-1.5 rounded-full border border-accent-line bg-accent-soft px-3 text-caption font-semibold text-accent-ink">
        <FlaskConical aria-hidden className="size-4" />
        {t("answer.savedDemo")}
      </span>
    );
  }
  if (fallbackUsed) {
    return (
      <span className="inline-flex min-h-8 items-center gap-1.5 rounded-full border border-line-strong bg-surface-2 px-3 text-caption font-semibold text-muted">
        <LifeBuoy aria-hidden className="size-4" />
        {t("answer.backup")}
      </span>
    );
  }
  return null;
}

function SourceChips({ sources }: { sources: SourceRef[] }) {
  const { t } = useLanguage();
  if (sources.length === 0) return null;
  const chip =
    "inline-flex min-h-12 max-w-full items-center gap-1.5 rounded-full border border-primary-line bg-primary-soft px-3.5 py-1 text-caption font-semibold text-primary";
  return (
    <div className="mt-3 border-t border-line pt-3">
      <p className="text-small text-muted">{t("ask.sources")}</p>
      <ul className="mt-2 flex flex-wrap gap-2">
        {sources.map((source, index) => (
          <li key={`${source.id}-${index}`} lang="en" className="max-w-full">
            {source.url ? (
              <a
                href={source.url}
                target="_blank"
                rel="noopener noreferrer"
                aria-label={t("answer.openSource", { title: source.title })}
                className={cn(chip, "transition-colors duration-150 ease-civic hover:border-primary")}
              >
                <b className="font-extrabold">{index + 1}</b>
                <span className="truncate">{source.title}</span>
                <ExternalLink aria-hidden className="size-4 shrink-0" />
              </a>
            ) : (
              <span className={chip}>
                <b className="font-extrabold">{index + 1}</b>
                <FileText aria-hidden className="size-4 shrink-0" />
                <span className="truncate">{source.title}</span>
              </span>
            )}
          </li>
        ))}
      </ul>
    </div>
  );
}

function ReadAloudButton({ text, lang }: { text: string; lang: Lang }) {
  const { t } = useLanguage();
  const { available, speaking, speak } = useReadAloud(lang);
  if (!available) return null;
  return (
    <button
      type="button"
      onClick={() => void speak(text)}
      aria-pressed={speaking}
      className="inline-flex min-h-12 items-center gap-2 rounded-full border border-primary-line bg-surface px-4 text-small font-semibold text-primary transition-colors duration-150 ease-civic hover:bg-primary-soft motion-safe:active:scale-[.98]"
    >
      {speaking ? <Square aria-hidden className="size-4" /> : <Volume2 aria-hidden className="size-5" />}
      {speaking ? t("answer.stopReading") : t("answer.readAloud")}
    </button>
  );
}

/** One answer from the official rules, or the designed "not in the official rules" state. */
export function AnswerCard({ answer, compact = false }: { answer: AnswerData; compact?: boolean }) {
  const { t } = useLanguage();
  const shell = cn(
    "rounded-[6px_20px_20px_20px] border shadow-1",
    compact ? "max-w-[92%] p-4" : "p-4 md:p-5",
  );

  if (!answer.found) {
    return (
      <div className={cn(shell, "border-line-strong bg-surface-2")}>
        <div className="flex items-start gap-3">
          <IconTile icon={SearchX} tone="plain" className="bg-surface" />
          <div className="min-w-0">
            <p className="font-bold text-ink">{t("answer.notFound.title")}</p>
            <p lang={answer.lang} className="mt-1 text-body text-ink">
              {answer.text}
            </p>
            <p className="mt-2 text-small text-muted">{t("answer.notFound.tip")}</p>
          </div>
        </div>
        <div className="mt-3 flex flex-wrap items-center gap-2">
          <ReadAloudButton text={plainAnswerText(answer.text)} lang={answer.lang} />
          <ProviderTag provider={answer.provider} fallbackUsed={answer.fallbackUsed} />
        </div>
        <FeedbackButtons answer={answer} />
      </div>
    );
  }

  return (
    <div className={cn(shell, "border-line bg-surface")}>
      <div className="flex flex-wrap items-center justify-between gap-2">
        <p className="flex items-center gap-2 text-small font-bold text-primary">
          <BookOpenCheck aria-hidden className="size-5" />
          {t("ask.answerLabel")}
        </p>
        <ProviderTag provider={answer.provider} fallbackUsed={answer.fallbackUsed} />
      </div>
      <p lang={answer.lang} className="mt-2 whitespace-pre-wrap text-body text-ink">
        {renderAnswerText(answer.text)}
      </p>
      <div className="mt-3">
        <ReadAloudButton text={plainAnswerText(answer.text)} lang={answer.lang} />
      </div>
      <SourceChips sources={answer.sources} />
      <FeedbackButtons answer={answer} />
    </div>
  );
}
