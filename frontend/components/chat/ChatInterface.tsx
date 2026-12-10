"use client";

import {
  forwardRef,
  useCallback,
  useEffect,
  useImperativeHandle,
  useRef,
  useState,
  type ChangeEvent,
  type KeyboardEvent as ReactKeyboardEvent,
} from "react";
import { BookOpenCheck, CircleCheck, FileText, FlaskConical, Mic, MicOff, Paperclip, SendHorizontal, ShieldCheck, TriangleAlert } from "lucide-react";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { queryRag } from "@/lib/api";
import { LOCALE_TAGS, type TranslationKey } from "@/lib/i18n/dictionaries";
import { useLanguage } from "@/lib/LanguageContext";
import { createSpeechRecognition, type SpeechRecognitionInstance } from "@/lib/speech";
import { cn } from "@/lib/utils";

export type OcrFields = {
  name: string;
  dob: string;
  idNumber: string;
};

export type BotContent =
  | { type: "welcome" }
  | { type: "text"; text: string; sources?: string[]; lang?: string }
  | { type: "notice"; key: TranslationKey }
  | { type: "ocrResult" }
  | { type: "digilocker" }
  | { type: "receipt"; urn: string };

export type ChatMessage =
  | { id: string; role: "user"; text: string }
  | { id: string; role: "bot"; content: BotContent };

export type ChatHandle = {
  reset: () => void;
  quickPrompt: (text: string) => void;
};

// TODO(Phase 3): replace this sample with the real result of POST /api/ocr/extract.
// Obvious specimen data only; it is labelled "Sample details (demo)" on screen.
const SAMPLE_OCR: OcrFields = {
  name: "SPECIMEN PATEL",
  dob: "01/01/1990",
  idNumber: "XXXX-XXXX-4321",
};

const SAMPLE_CONFIDENCES: Record<keyof OcrFields, number> = {
  name: 0.93,
  dob: 0.71,
  idNumber: 0.96,
};

const FIELD_LABELS: Record<keyof OcrFields, TranslationKey> = {
  name: "fields.name",
  dob: "fields.dob",
  idNumber: "fields.idLast4",
};

const LOW_CONFIDENCE = 0.75;
const OTP_LENGTH = 6;

const BOT_CARD = "max-w-[92%] rounded-[6px_20px_20px_20px] border border-line bg-surface p-4 shadow-1";

function id(): string {
  if (typeof crypto !== "undefined" && typeof crypto.randomUUID === "function") return crypto.randomUUID();
  return Math.random().toString(36).slice(2, 15);
}

const initialMessages = (): ChatMessage[] => [{ id: id(), role: "bot", content: { type: "welcome" } }];

function SampleResultCard({ onConfirm }: { onConfirm: () => void }) {
  const { t } = useLanguage();
  const [fields, setFields] = useState<OcrFields>(SAMPLE_OCR);

  return (
    <div className={cn(BOT_CARD, "flex w-full flex-col gap-3")}>
      <p className="flex items-center gap-2 text-small font-semibold text-accent-ink">
        <FlaskConical aria-hidden className="size-5 shrink-0" />
        {t("chat.sample.title")}
      </p>
      {(Object.keys(fields) as Array<keyof OcrFields>).map((key) => {
        const confidence = SAMPLE_CONFIDENCES[key];
        const low = confidence < LOW_CONFIDENCE;
        const inputId = `sample-${key}`;
        return (
          <div key={key} className="flex flex-col gap-1.5">
            <div className="flex items-center justify-between gap-2">
              <label htmlFor={inputId} className="text-small font-semibold text-ink">
                {t(FIELD_LABELS[key])}
              </label>
              <span
                className={cn(
                  "inline-flex items-center gap-1 rounded-full border px-2.5 text-caption font-bold tabular-nums",
                  low ? "border-accent-line bg-accent-soft text-accent-ink" : "border-primary-line bg-primary-soft text-primary",
                )}
              >
                {low ? <TriangleAlert aria-hidden className="size-4" /> : null}
                {Math.round(confidence * 100)}%
              </span>
            </div>
            <Input
              id={inputId}
              value={fields[key]}
              inputMode={key === "idNumber" ? "numeric" : "text"}
              aria-invalid={low || undefined}
              onChange={(event) => setFields((current) => ({ ...current, [key]: event.target.value }))}
              className={low ? "border-accent" : undefined}
            />
            {low ? <p className="text-caption text-accent-ink">{t("status.lowConfidence")}</p> : null}
          </div>
        );
      })}
      <Button block size="sm" onClick={onConfirm}>
        {t("chat.confirm")}
      </Button>
    </div>
  );
}

function SandboxOtpCard({ onMatch, onMismatch }: { onMatch: () => void; onMismatch: () => void }) {
  const { t } = useLanguage();
  const [digits, setDigits] = useState<string[]>(Array(OTP_LENGTH).fill(""));
  const inputs = useRef<Array<HTMLInputElement | null>>([]);
  const ready = digits.every((digit) => digit !== "");

  function setDigit(index: number, value: string) {
    const digit = value.replace(/\D/g, "").slice(-1);
    setDigits((current) => current.map((d, i) => (i === index ? digit : d)));
    if (digit && index < OTP_LENGTH - 1) inputs.current[index + 1]?.focus();
  }

  function handleKeyDown(index: number, event: ReactKeyboardEvent<HTMLInputElement>) {
    if (event.key === "Backspace" && digits[index] === "" && index > 0) inputs.current[index - 1]?.focus();
  }

  return (
    <div className={cn(BOT_CARD, "flex w-full flex-col gap-3")}>
      <p className="flex items-center gap-2 text-small font-bold text-primary">
        <ShieldCheck aria-hidden className="size-5" />
        {t("chat.otp.title")}
      </p>
      <p className="text-small text-ink">{t("chat.otp.body")}</p>
      <div className="grid grid-cols-6 gap-1.5">
        {digits.map((digit, index) => (
          <Input
            key={index}
            ref={(element) => {
              inputs.current[index] = element;
            }}
            value={digit}
            inputMode="numeric"
            maxLength={1}
            aria-label={t("chat.otp.digit", { n: index + 1 })}
            onChange={(event) => setDigit(index, event.target.value)}
            onKeyDown={(event) => handleKeyDown(index, event)}
            className="px-0 text-center text-[1.25rem] font-bold"
          />
        ))}
      </div>
      <div className="flex flex-col gap-2 sm:flex-row">
        <Button size="sm" className="flex-1" disabled={!ready} onClick={onMatch}>
          {t("chat.otp.match")}
        </Button>
        <Button size="sm" variant="secondary" className="flex-1" disabled={!ready} onClick={onMismatch}>
          {t("chat.otp.mismatch")}
        </Button>
      </div>
    </div>
  );
}

function SavedCard({ urn }: { urn: string }) {
  const { t } = useLanguage();
  return (
    <div className={cn(BOT_CARD, "flex items-start gap-3")}>
      <span className="grid size-8 shrink-0 place-items-center rounded-full bg-primary text-white">
        <CircleCheck aria-hidden className="size-[18px]" strokeWidth={2.25} />
      </span>
      <div className="min-w-0">
        <p className="font-bold text-ink">{t("chat.saved.title")}</p>
        <p className="mt-1 text-small text-muted">{t("chat.saved.body")}</p>
        <p className="mt-1.5 inline-block rounded-mark bg-primary-soft px-2.5 py-1 font-bold tabular-nums tracking-[0.02em] text-primary">{urn}</p>
      </div>
    </div>
  );
}

/** Service-page assistant. Fills the height of its container. */
export const ChatInterface = forwardRef<ChatHandle>(function ChatInterface(_props, ref) {
  const { t, lang } = useLanguage();
  const [messages, setMessages] = useState<ChatMessage[]>(initialMessages);
  const [input, setInput] = useState("");
  const [listening, setListening] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<TranslationKey | null>(null);

  const fileInputRef = useRef<HTMLInputElement>(null);
  const recognitionRef = useRef<SpeechRecognitionInstance | null>(null);
  const scrollRef = useRef<HTMLDivElement>(null);

  const appendUser = useCallback((text: string) => {
    setMessages((current) => [...current, { id: id(), role: "user", text }]);
  }, []);

  const appendBot = useCallback((content: BotContent) => {
    setMessages((current) => [...current, { id: id(), role: "bot", content }]);
  }, []);

  const ask = useCallback(
    async (question: string) => {
      setLoading(true);
      setError(null);
      try {
        const response = await queryRag(question, lang);
        appendBot({ type: "text", text: response.answer, sources: response.sources, lang });
      } catch {
        setError("ask.error");
      } finally {
        setLoading(false);
      }
    },
    [appendBot, lang],
  );

  useImperativeHandle(
    ref,
    () => ({
      reset: () => {
        setMessages(initialMessages());
        setError(null);
      },
      quickPrompt: (text: string) => {
        appendUser(text);
        void ask(text);
      },
    }),
    [appendUser, ask],
  );

  // Scroll inside the chat panel only (scrollIntoView would also scroll the page).
  useEffect(() => {
    const panel = scrollRef.current;
    if (panel) panel.scrollTop = panel.scrollHeight;
  }, [messages, loading]);

  useEffect(() => () => recognitionRef.current?.stop(), []);

  function handleSend() {
    const trimmed = input.trim();
    if (!trimmed || loading) return;
    appendUser(trimmed);
    setInput("");
    void ask(trimmed);
  }

  function handleFileChange(event: ChangeEvent<HTMLInputElement>) {
    const chosen = event.target.files?.item(0);
    if (chosen) {
      appendUser(t("chat.attached", { name: chosen.name }));
      appendBot({ type: "ocrResult" });
    }
    event.target.value = "";
  }

  function toggleMic() {
    if (listening) {
      recognitionRef.current?.stop();
      setListening(false);
      return;
    }
    const recognition = createSpeechRecognition();
    if (!recognition) {
      setError("ask.micUnsupported");
      return;
    }
    recognition.lang = LOCALE_TAGS[lang];
    recognition.interimResults = false;
    recognition.continuous = false;
    recognition.onresult = (event) => {
      const transcript = event.results[0]?.[0]?.transcript ?? "";
      if (transcript) setInput((current) => (current ? `${current} ${transcript}` : transcript));
    };
    recognition.onend = () => setListening(false);
    recognition.onerror = () => setListening(false);
    recognitionRef.current = recognition;
    recognition.start();
    setListening(true);
  }

  return (
    <div className="flex h-full min-w-0 flex-col bg-bg">
      <div ref={scrollRef} className="flex-1 space-y-3 overflow-y-auto p-4" aria-live="polite">
        {messages.map((message) => {
          if (message.role === "user") {
            return (
              <div key={message.id} className="flex justify-end">
                <p className="ml-10 max-w-[85%] whitespace-pre-wrap rounded-[20px_20px_6px_20px] bg-primary px-4 py-2.5 text-body text-white">
                  {message.text}
                </p>
              </div>
            );
          }
          const { content } = message;
          if (content.type === "welcome" || content.type === "notice") {
            return (
              <div key={message.id} className="flex">
                <p className={cn(BOT_CARD, "text-body text-ink")}>{t(content.type === "welcome" ? "chat.welcome" : content.key)}</p>
              </div>
            );
          }
          if (content.type === "text") {
            return (
              <div key={message.id} className="flex">
                <div className={BOT_CARD}>
                  <p className="flex items-center gap-2 text-small font-bold text-primary">
                    <BookOpenCheck aria-hidden className="size-5" />
                    {t("ask.answerLabel")}
                  </p>
                  <p lang={content.lang} className="mt-1.5 whitespace-pre-wrap text-body text-ink">
                    {content.text}
                  </p>
                  {content.sources && content.sources.length > 0 ? (
                    <ul className="mt-3 flex flex-wrap gap-2 border-t border-line pt-3" aria-label={t("ask.sources")}>
                      {content.sources.map((source, index) => (
                        <li
                          key={`${source}-${index}`}
                          lang="en"
                          className="inline-flex min-h-10 items-center gap-1.5 rounded-full border border-primary-line bg-primary-soft px-3 text-caption font-semibold text-primary"
                        >
                          <b className="font-extrabold">{index + 1}</b>
                          <FileText aria-hidden className="size-4" />
                          {source}
                        </li>
                      ))}
                    </ul>
                  ) : null}
                </div>
              </div>
            );
          }
          if (content.type === "ocrResult") {
            return (
              <div key={message.id} className="flex">
                <SampleResultCard onConfirm={() => appendBot({ type: "digilocker" })} />
              </div>
            );
          }
          if (content.type === "digilocker") {
            return (
              <div key={message.id} className="flex">
                <SandboxOtpCard
                  onMatch={() =>
                    appendBot({ type: "receipt", urn: `DEMO-${new Date().getFullYear()}-${Math.random().toString(16).slice(2, 6).toUpperCase()}` })
                  }
                  onMismatch={() => appendBot({ type: "notice", key: "chat.mismatch" })}
                />
              </div>
            );
          }
          return (
            <div key={message.id} className="flex">
              <SavedCard urn={content.urn} />
            </div>
          );
        })}

        {loading ? (
          <div className="flex">
            <p role="status" className={cn(BOT_CARD, "text-small font-semibold text-primary")}>
              {t("ask.thinking")}
            </p>
          </div>
        ) : null}
      </div>

      {error ? (
        <p role="alert" className="mx-4 mb-2 rounded-btn bg-danger-soft px-3 py-2 text-caption font-medium text-danger">
          {t(error)}
        </p>
      ) : null}

      <div className="flex items-center gap-1.5 border-t border-line bg-surface p-2">
        <Button variant="ghost" size="icon" aria-label={t("chat.attach")} onClick={() => fileInputRef.current?.click()}>
          <Paperclip aria-hidden />
        </Button>
        <input ref={fileInputRef} type="file" accept="image/*,.pdf" className="hidden" onChange={handleFileChange} />
        <label htmlFor="service-chat-input" className="sr-only">
          {t("ask.inputLabel")}
        </label>
        <input
          id="service-chat-input"
          value={input}
          onChange={(event) => setInput(event.target.value)}
          onKeyDown={(event) => {
            if (event.key === "Enter") handleSend();
          }}
          placeholder={t("ask.placeholder")}
          autoComplete="off"
          className="min-h-12 min-w-0 flex-1 rounded-full border border-line-strong bg-bg px-4 text-body text-ink placeholder:text-muted focus-visible:border-primary"
        />
        <button
          type="button"
          onClick={toggleMic}
          aria-pressed={listening}
          aria-label={listening ? t("ask.micStop") : t("ask.mic")}
          className={cn(
            "grid size-12 shrink-0 place-items-center rounded-full border transition-colors",
            listening ? "border-danger bg-danger-soft text-danger" : "border-primary-line bg-primary-soft text-primary",
          )}
        >
          {listening ? <MicOff aria-hidden className="size-5" /> : <Mic aria-hidden className="size-5" />}
        </button>
        <button
          type="button"
          onClick={handleSend}
          disabled={loading || input.trim().length === 0}
          aria-label={t("ask.send")}
          className="grid size-12 shrink-0 place-items-center rounded-full bg-primary text-white transition-colors hover:bg-primary-hover disabled:opacity-50"
        >
          <SendHorizontal aria-hidden className="size-5" />
        </button>
      </div>
    </div>
  );
});
