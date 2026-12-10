"use client";

import { AnimatePresence, motion } from "framer-motion";
import { Mic, MicOff, SendHorizontal, Sparkles } from "lucide-react";
import { useEffect, useRef, useState, type FormEvent } from "react";

import { AnswerCard, renderAnswerText, toAnswerData, type AnswerData } from "@/components/answer/AnswerCard";
import { Chip } from "@/components/common/Chip";
import { IconTile } from "@/components/common/IconTile";
import { ErrorState } from "@/components/common/States";
import { Card } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { ApiError, askQuestion } from "@/lib/api";
import { useFeature } from "@/lib/features";
import type { TranslationKey } from "@/lib/i18n/dictionaries";
import { useLanguage } from "@/lib/LanguageContext";
import { fadeUp } from "@/lib/motion";
import { useVoiceInput } from "@/lib/useVoiceInput";
import { cn } from "@/lib/utils";

type Message = { id: string; role: "user"; text: string } | { id: string; role: "answer"; answer: AnswerData };

const SUGGESTIONS: TranslationKey[] = ["ask.suggest.1", "ask.suggest.2", "ask.suggest.3"];

/**
 * Ask a question in the chosen UI language, so Hindi and Gujarati questions go through the
 * multilingual pipeline. With `streaming` on (round 2) the answer appears as it is written
 * (POST /api/rag/stream), with a fallback to POST /api/rag/query. Answers show their sources,
 * a tag when a backup or saved answer was used, and "Read aloud".
 */
export function AskChat() {
  const { t, lang } = useLanguage();
  const [messages, setMessages] = useState<Message[]>([]);
  const [question, setQuestion] = useState("");
  const [loading, setLoading] = useState(false);
  const [failed, setFailed] = useState<string | null>(null);
  const [rateLimited, setRateLimited] = useState(false);
  // Text received so far while an answer streams in (feature `streaming`).
  const [partial, setPartial] = useState<string | null>(null);
  const streaming = useFeature("streaming");
  const voice = useVoiceInput(lang, setQuestion);
  const endRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [messages, loading, partial]);

  async function ask(text: string) {
    const trimmed = text.trim();
    if (!trimmed || loading) return;
    setQuestion("");
    setFailed(null);
    setRateLimited(false);
    setMessages((current) => [...current, { id: crypto.randomUUID(), role: "user", text: trimmed }]);
    setLoading(true);
    try {
      const response = await askQuestion(trimmed, lang, { streaming, onDelta: setPartial });
      setMessages((current) => [...current, { id: crypto.randomUUID(), role: "answer", answer: toAnswerData(response, lang) }]);
    } catch (error) {
      setRateLimited(error instanceof ApiError && error.status === 429);
      setFailed(trimmed);
    } finally {
      setPartial(null);
      setLoading(false);
    }
  }

  function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    void ask(question);
  }

  return (
    <div className="flex flex-col gap-4 pb-4">
      {messages.length === 0 && !loading ? (
        <div className="enter">
          <Card className="flex flex-col items-start gap-3 p-4 md:p-6">
            <IconTile icon={Sparkles} />
            <h2 className="type-h3 text-ink">{t("ask.empty.title")}</h2>
            <p className="text-body text-muted">{t("ask.empty.body")}</p>
          </Card>
        </div>
      ) : null}

      <ol className="flex flex-col gap-4" aria-live="polite">
        <AnimatePresence initial={false}>
          {messages.map((message) =>
            message.role === "user" ? (
              <motion.li key={message.id} variants={fadeUp} initial="hidden" animate="show" className="flex justify-end">
                <p className="ml-12 max-w-[85%] whitespace-pre-wrap rounded-[20px_20px_6px_20px] bg-primary px-4 py-3 text-body text-white">
                  <span className="sr-only">{t("ask.you")}: </span>
                  {message.text}
                </p>
              </motion.li>
            ) : (
              <motion.li key={message.id} variants={fadeUp} initial="hidden" animate="show">
                <AnswerCard answer={message.answer} />
              </motion.li>
            ),
          )}
        </AnimatePresence>
      </ol>

      {loading && partial ? (
        <Card className="rounded-[6px_20px_20px_20px] p-4 md:p-5" aria-busy="true">
          <span role="status" className="text-small font-semibold text-primary">
            {t("ask.thinking")}
          </span>
          <p lang={lang} className="mt-2 whitespace-pre-wrap text-body text-ink">
            {renderAnswerText(partial)}
            <span aria-hidden className="ml-0.5 inline-block h-5 w-1.5 translate-y-1 rounded-full bg-primary/60 motion-safe:animate-pulse" />
          </p>
        </Card>
      ) : loading ? (
        <Card className="flex flex-col gap-2.5 rounded-[6px_20px_20px_20px] p-4" aria-busy="true">
          <span role="status" className="text-small font-semibold text-primary">
            {t("ask.thinking")}
          </span>
          <Skeleton className="h-4 w-full rounded-full" />
          <Skeleton className="h-4 w-2/3 rounded-full" />
        </Card>
      ) : null}

      {failed && !loading ? <ErrorState body={rateLimited ? t("ask.rateLimited") : t("ask.error")} onRetry={() => void ask(failed)} /> : null}
      <div ref={endRef} />

      {/* Composer: suggestions live inside it, so the input can never cover them. */}
      <div className="sticky bottom-0 z-20 -mx-4 mt-2 border-t border-line bg-white/[.96] px-4 pb-[max(12px,env(safe-area-inset-bottom))] pt-3 backdrop-blur-md md:mx-0 md:rounded-card md:border md:shadow-2">
        {!loading ? (
          <div className="mb-3 flex flex-col gap-2">
            <p className="text-caption font-medium text-muted">{t("ask.suggestions")}</p>
            <div className="scroll-row -mr-4 pr-6 md:mr-0">
              {SUGGESTIONS.map((key) => (
                <Chip key={key} tone="plain" onClick={() => void ask(t(key))}>
                  {t(key)}
                </Chip>
              ))}
            </div>
          </div>
        ) : null}
        {voice.listening ? (
          <p role="status" className="mb-2 text-caption font-semibold text-primary">
            {t("ask.listening")}
          </p>
        ) : null}
        <form onSubmit={onSubmit} className="flex items-center gap-2">
          <label htmlFor="ask-input" className="sr-only">
            {t("ask.inputLabel")}
          </label>
          <input
            id="ask-input"
            value={question}
            onChange={(event) => setQuestion(event.target.value)}
            placeholder={t("ask.placeholder")}
            autoComplete="off"
            className="min-h-[3.25rem] min-w-0 flex-1 rounded-full border border-line-strong bg-bg px-4 text-[1.0625rem] text-ink placeholder:text-muted focus-visible:border-primary"
          />
          {voice.supported ? (
            <button
              type="button"
              onClick={voice.toggle}
              aria-pressed={voice.listening}
              aria-label={voice.listening ? t("ask.micStop") : t("ask.mic")}
              className={cn(
                "grid size-[3.25rem] shrink-0 place-items-center rounded-full border transition-colors",
                voice.listening ? "border-danger bg-danger-soft text-danger" : "border-primary-line bg-primary-soft text-primary",
              )}
            >
              {voice.listening ? <MicOff aria-hidden className="size-6" /> : <Mic aria-hidden className="size-6" />}
            </button>
          ) : null}
          <button
            type="submit"
            disabled={loading || question.trim().length === 0}
            aria-label={t("ask.send")}
            className="grid size-[3.25rem] shrink-0 place-items-center rounded-full bg-primary text-white transition-colors hover:bg-primary-hover disabled:opacity-50"
          >
            <SendHorizontal aria-hidden className="size-6" />
          </button>
        </form>
        {!voice.supported ? <p className="mt-2 text-caption text-muted">{t("ask.micUnsupported")}</p> : null}
      </div>
    </div>
  );
}
