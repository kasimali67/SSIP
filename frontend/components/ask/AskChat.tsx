"use client";

import { AnimatePresence, motion } from "framer-motion";
import { BookOpenCheck, FileText, Mic, MicOff, SendHorizontal, Sparkles } from "lucide-react";
import { useEffect, useRef, useState, type FormEvent } from "react";

import { Chip } from "@/components/common/Chip";
import { IconTile } from "@/components/common/IconTile";
import { ErrorState } from "@/components/common/States";
import { Card } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { queryRag } from "@/lib/api";
import { LOCALE_TAGS, type TranslationKey } from "@/lib/i18n/dictionaries";
import { useLanguage } from "@/lib/LanguageContext";
import { fadeUp } from "@/lib/motion";
import { createSpeechRecognition, type SpeechRecognitionInstance } from "@/lib/speech";
import { cn } from "@/lib/utils";

type Message =
  | { id: string; role: "user"; text: string }
  | { id: string; role: "answer"; text: string; sources: string[]; lang: string };

const SUGGESTIONS: TranslationKey[] = ["ask.suggest.1", "ask.suggest.2", "ask.suggest.3"];

/**
 * Ask a question: POST /api/rag/query with the chosen UI language, so Hindi and
 * Gujarati questions go through the multilingual pipeline. Answers show their sources.
 */
export function AskChat() {
  const { t, lang } = useLanguage();
  const [messages, setMessages] = useState<Message[]>([]);
  const [question, setQuestion] = useState("");
  const [loading, setLoading] = useState(false);
  const [failed, setFailed] = useState<string | null>(null);
  const [listening, setListening] = useState(false);
  const [micNote, setMicNote] = useState(false);
  const recognitionRef = useRef<SpeechRecognitionInstance | null>(null);
  const endRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [messages, loading]);

  useEffect(() => () => recognitionRef.current?.stop(), []);

  async function ask(text: string) {
    const trimmed = text.trim();
    if (!trimmed || loading) return;
    setQuestion("");
    setFailed(null);
    setMessages((current) => [...current, { id: crypto.randomUUID(), role: "user", text: trimmed }]);
    setLoading(true);
    try {
      const response = await queryRag(trimmed, lang);
      setMessages((current) => [
        ...current,
        { id: crypto.randomUUID(), role: "answer", text: response.answer, sources: response.sources, lang },
      ]);
    } catch {
      setFailed(trimmed);
    } finally {
      setLoading(false);
    }
  }

  function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    void ask(question);
  }

  function toggleMic() {
    if (listening) {
      recognitionRef.current?.stop();
      return;
    }
    const recognition = createSpeechRecognition();
    if (!recognition) {
      setMicNote(true);
      return;
    }
    recognition.lang = LOCALE_TAGS[lang];
    recognition.interimResults = false;
    recognition.continuous = false;
    recognition.onresult = (event) => {
      const transcript = event.results[0]?.[0]?.transcript ?? "";
      if (transcript) setQuestion(transcript);
    };
    recognition.onend = () => setListening(false);
    recognition.onerror = () => setListening(false);
    recognitionRef.current = recognition;
    setListening(true);
    recognition.start();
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
                <Card className="rounded-[6px_20px_20px_20px] p-4 md:p-5">
                  <p className="flex items-center gap-2 text-small font-bold text-primary">
                    <BookOpenCheck aria-hidden className="size-5" />
                    {t("ask.answerLabel")}
                  </p>
                  <p lang={message.lang} className="mt-2 whitespace-pre-wrap text-body text-ink">
                    {message.text}
                  </p>
                  {message.sources.length > 0 ? (
                    <>
                      <p className="mt-3 text-small text-muted">{t("ask.sources")}</p>
                      <ul className="mt-2 flex flex-wrap gap-2">
                        {message.sources.map((source, index) => (
                          <li
                            key={`${source}-${index}`}
                            lang="en"
                            className="inline-flex min-h-12 items-center gap-1.5 rounded-full border border-primary-line bg-primary-soft px-3.5 py-1 text-caption font-semibold text-primary"
                          >
                            <b className="font-extrabold">{index + 1}</b>
                            <FileText aria-hidden className="size-4" />
                            {source}
                          </li>
                        ))}
                      </ul>
                    </>
                  ) : null}
                </Card>
              </motion.li>
            ),
          )}
        </AnimatePresence>
      </ol>

      {loading ? (
        <Card className="flex flex-col gap-2.5 rounded-[6px_20px_20px_20px] p-4" aria-busy="true">
          <span role="status" className="text-small font-semibold text-primary">
            {t("ask.thinking")}
          </span>
          <Skeleton className="h-4 w-full rounded-full" />
          <Skeleton className="h-4 w-2/3 rounded-full" />
        </Card>
      ) : null}

      {failed && !loading ? <ErrorState body={t("ask.error")} onRetry={() => void ask(failed)} /> : null}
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
        {micNote ? (
          <p role="status" className="mb-2 text-caption text-muted">
            {t("ask.micUnsupported")}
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
          <button
            type="button"
            onClick={toggleMic}
            aria-pressed={listening}
            aria-label={listening ? t("ask.micStop") : t("ask.mic")}
            className={cn(
              "grid size-[3.25rem] shrink-0 place-items-center rounded-full border transition-colors",
              listening ? "border-danger bg-danger-soft text-danger" : "border-primary-line bg-primary-soft text-primary",
            )}
          >
            {listening ? <MicOff aria-hidden className="size-6" /> : <Mic aria-hidden className="size-6" />}
          </button>
          <button
            type="submit"
            disabled={loading || question.trim().length === 0}
            aria-label={t("ask.send")}
            className="grid size-[3.25rem] shrink-0 place-items-center rounded-full bg-primary text-white transition-colors hover:bg-primary-hover disabled:opacity-50"
          >
            <SendHorizontal aria-hidden className="size-6" />
          </button>
        </form>
      </div>
    </div>
  );
}
