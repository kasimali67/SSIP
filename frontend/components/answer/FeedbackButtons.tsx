"use client";

import { Check, ThumbsDown, ThumbsUp } from "lucide-react";
import { useState } from "react";

import type { AnswerData } from "@/components/answer/AnswerCard";
import { sendFeedback } from "@/lib/api";
import { useFeature } from "@/lib/features";
import { useLanguage } from "@/lib/LanguageContext";
import { cn } from "@/lib/utils";

type Status = "idle" | "sending" | "sent" | "error";

/**
 * "Was this useful?" under an answer (feature `feedback`). Sends only: useful or not,
 * language, provider, found, and the cited source ids. Never the question or the answer.
 */
export function FeedbackButtons({ answer }: { answer: AnswerData }) {
  const { t } = useLanguage();
  const enabled = useFeature("feedback");
  const [status, setStatus] = useState<Status>("idle");
  const [choice, setChoice] = useState<boolean | null>(null);

  if (!enabled) return null;

  async function send(helpful: boolean) {
    setChoice(helpful);
    setStatus("sending");
    try {
      await sendFeedback({
        helpful,
        language: answer.lang,
        provider: answer.provider,
        found: answer.found,
        source_ids: answer.sources.map((source) => source.id).slice(0, 8),
      });
      setStatus("sent");
    } catch {
      setStatus("error");
    }
  }

  if (status === "sent") {
    return (
      <p role="status" className="mt-3 flex items-center gap-2 text-small font-semibold text-primary">
        <Check aria-hidden className="size-5" />
        {t("feedback.thanks")}
      </p>
    );
  }

  const button =
    "inline-flex min-h-12 items-center gap-2 rounded-full border px-4 text-small font-semibold transition-colors duration-150 ease-civic motion-safe:active:scale-[.98] disabled:opacity-60";

  return (
    <div className="mt-3 flex flex-wrap items-center gap-2 border-t border-line pt-3">
      <p className="mr-1 text-small text-muted">{t("feedback.question")}</p>
      <button
        type="button"
        disabled={status === "sending"}
        aria-pressed={choice === true}
        onClick={() => void send(true)}
        className={cn(button, choice === true ? "border-primary bg-primary-soft text-primary" : "border-line-strong bg-surface text-ink hover:bg-surface-2")}
      >
        <ThumbsUp aria-hidden className="size-5" strokeWidth={1.75} />
        {t("feedback.useful")}
      </button>
      <button
        type="button"
        disabled={status === "sending"}
        aria-pressed={choice === false}
        onClick={() => void send(false)}
        className={cn(button, choice === false ? "border-primary bg-primary-soft text-primary" : "border-line-strong bg-surface text-ink hover:bg-surface-2")}
      >
        <ThumbsDown aria-hidden className="size-5" strokeWidth={1.75} />
        {t("feedback.notUseful")}
      </button>
      {status === "error" ? (
        <p role="alert" className="w-full text-small text-danger">
          {t("feedback.error")}
        </p>
      ) : null}
    </div>
  );
}
