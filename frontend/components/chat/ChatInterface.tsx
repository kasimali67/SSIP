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
import {
  CircleCheck,
  FlaskConical,
  IdCard,
  Mic,
  MicOff,
  Paperclip,
  RotateCcw,
  ScanLine,
  SendHorizontal,
  ShieldCheck,
  TriangleAlert,
} from "lucide-react";

import { AnswerCard, toAnswerData, type AnswerData } from "@/components/answer/AnswerCard";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Skeleton } from "@/components/ui/skeleton";
import { extractOcr, loadSampleDocument, queryRag, type OcrExtractResponse } from "@/lib/api";
import type { TranslationKey } from "@/lib/i18n/dictionaries";
import { useLanguage } from "@/lib/LanguageContext";
import { useVoiceInput } from "@/lib/useVoiceInput";
import { cn } from "@/lib/utils";
import { savePendingFields } from "@/lib/verificationStore";

export type OcrFields = {
  name: string;
  dob: string;
  idNumber: string;
};

/** Fields the person confirmed in the chat (ID number already masked to the last 4 digits). */
export type ConfirmedDocument = { name: string; dob: string };

export type BotContent =
  | { type: "welcome" }
  | { type: "answer"; answer: AnswerData }
  | { type: "notice"; key: TranslationKey }
  | { type: "ocrResult"; result: OcrExtractResponse }
  | { type: "ocrError" }
  | { type: "digilocker" }
  | { type: "receipt"; urn: string };

export type ChatMessage =
  | { id: string; role: "user"; text: string }
  | { id: string; role: "bot"; content: BotContent };

export type ChatHandle = {
  reset: () => void;
  quickPrompt: (text: string) => void;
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

/** The fields read from the photo by POST /api/ocr/extract. Every value stays editable. */
function OcrResultCard({
  result,
  onConfirm,
}: {
  result: OcrExtractResponse;
  onConfirm: (fields: OcrFields, confidences: Record<keyof OcrFields, number>) => void;
}) {
  const { t } = useLanguage();
  const [fields, setFields] = useState<OcrFields>({
    name: result.name.value ?? "",
    dob: result.dob.value ?? "",
    idNumber: result.id_number.value ?? "",
  });
  const [confirmed, setConfirmed] = useState(false);
  const confidences: Record<keyof OcrFields, number> = {
    name: result.name.confidence,
    dob: result.dob.confidence,
    idNumber: result.id_number.confidence,
  };

  return (
    <div className={cn(BOT_CARD, "flex w-full flex-col gap-3")}>
      {result.is_demo ? (
        <p className="flex items-start gap-2 rounded-btn border border-accent-line bg-accent-soft px-3 py-2 text-small font-semibold text-accent-ink">
          <FlaskConical aria-hidden className="mt-0.5 size-5 shrink-0" />
          {t("ocr.demoResult")}
        </p>
      ) : (
        <p className="flex items-center gap-2 text-small font-semibold text-primary">
          <ScanLine aria-hidden className="size-5 shrink-0" />
          {t("chat.result.title")}
        </p>
      )}
      {(Object.keys(fields) as Array<keyof OcrFields>).map((key) => {
        const confidence = confidences[key];
        const low = confidence < LOW_CONFIDENCE;
        const inputId = `chat-ocr-${key}`;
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
                <span className="sr-only">{t("fields.readQuality")}: </span>
                {Math.round(confidence * 100)}%
              </span>
            </div>
            <Input
              id={inputId}
              value={fields[key]}
              disabled={confirmed}
              inputMode={key === "idNumber" ? "numeric" : "text"}
              aria-invalid={low || undefined}
              onChange={(event) => setFields((current) => ({ ...current, [key]: event.target.value }))}
              className={low ? "border-accent" : undefined}
            />
            {low ? <p className="text-caption text-accent-ink">{t("status.lowConfidence")}</p> : null}
          </div>
        );
      })}
      <Button
        block
        size="sm"
        disabled={confirmed}
        onClick={() => {
          setConfirmed(true);
          onConfirm(fields, confidences);
        }}
      >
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

type ChatInterfaceProps = {
  /** Called when the person confirms the details read from their document. */
  onDocumentConfirmed?: (document: ConfirmedDocument) => void;
  /** Service page the chat is on (part of the backend's 10-minute answer-cache key). */
  serviceId?: string;
};

/** Service-page assistant. Fills the height of its container. */
export const ChatInterface = forwardRef<ChatHandle, ChatInterfaceProps>(function ChatInterface({ onDocumentConfirmed, serviceId }, ref) {
  const { t, lang } = useLanguage();
  const [messages, setMessages] = useState<ChatMessage[]>(initialMessages);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState<"answer" | "document" | null>(null);
  const [error, setError] = useState<TranslationKey | null>(null);
  const voice = useVoiceInput(lang, (text) => setInput((current) => (current ? `${current} ${text}` : text)));

  const fileInputRef = useRef<HTMLInputElement>(null);
  const lastFileRef = useRef<File | null>(null);
  const scrollRef = useRef<HTMLDivElement>(null);

  const appendUser = useCallback((text: string) => {
    setMessages((current) => [...current, { id: id(), role: "user", text }]);
  }, []);

  const appendBot = useCallback((content: BotContent) => {
    setMessages((current) => [...current, { id: id(), role: "bot", content }]);
  }, []);

  const ask = useCallback(
    async (question: string) => {
      setLoading("answer");
      setError(null);
      try {
        const response = await queryRag(question, lang, serviceId);
        appendBot({ type: "answer", answer: toAnswerData(response, lang) });
      } catch {
        setError("ask.error");
      } finally {
        setLoading(null);
      }
    },
    [appendBot, lang, serviceId],
  );

  /** Sends the photo to the real reading endpoint (POST /api/ocr/extract). */
  const readDocument = useCallback(
    async (file: File) => {
      lastFileRef.current = file;
      setLoading("document");
      setError(null);
      try {
        const result = await extractOcr(file);
        appendBot({ type: "ocrResult", result });
      } catch {
        appendBot({ type: "ocrError" });
      } finally {
        setLoading(null);
      }
    },
    [appendBot],
  );

  async function trySample() {
    if (loading) return;
    appendUser(t("chat.trySample"));
    try {
      await readDocument(await loadSampleDocument());
    } catch {
      appendBot({ type: "ocrError" });
    }
  }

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

  function handleSend() {
    const trimmed = input.trim();
    if (!trimmed || loading) return;
    appendUser(trimmed);
    setInput("");
    void ask(trimmed);
  }

  function handleFileChange(event: ChangeEvent<HTMLInputElement>) {
    const chosen = event.target.files?.item(0);
    event.target.value = "";
    if (!chosen || loading) return;
    appendUser(t("chat.attached", { name: chosen.name }));
    void readDocument(chosen);
  }

  function handleConfirm(fields: OcrFields, confidences: Record<keyof OcrFields, number>) {
    savePendingFields({
      name: { value: fields.name, confidence: confidences.name },
      dob: { value: fields.dob, confidence: confidences.dob },
      id_last4: { value: fields.idNumber, confidence: confidences.idNumber },
    });
    if (onDocumentConfirmed) {
      onDocumentConfirmed({ name: fields.name, dob: fields.dob });
      appendBot({ type: "notice", key: "chat.filled" });
    }
    appendBot({ type: "digilocker" });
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
          if (content.type === "welcome") {
            return (
              <div key={message.id} className="flex flex-col items-start gap-2">
                <p className={cn(BOT_CARD, "text-body text-ink")}>{t("chat.welcome")}</p>
                <div className="flex max-w-[92%] flex-col items-start gap-1">
                  <Button size="sm" variant="secondary" onClick={() => void trySample()} disabled={loading !== null}>
                    <IdCard aria-hidden />
                    {t("chat.trySample")}
                  </Button>
                  <p className="px-1 text-caption text-muted">{t("chat.sampleNote")}</p>
                </div>
              </div>
            );
          }
          if (content.type === "notice") {
            return (
              <div key={message.id} className="flex">
                <p className={cn(BOT_CARD, "text-body text-ink")}>{t(content.key)}</p>
              </div>
            );
          }
          if (content.type === "answer") {
            return (
              <div key={message.id} className="flex">
                <AnswerCard answer={content.answer} compact />
              </div>
            );
          }
          if (content.type === "ocrResult") {
            return (
              <div key={message.id} className="flex">
                <OcrResultCard result={content.result} onConfirm={handleConfirm} />
              </div>
            );
          }
          if (content.type === "ocrError") {
            return (
              <div key={message.id} className="flex">
                <div role="alert" className={cn(BOT_CARD, "flex flex-col items-start gap-3 border-danger/30")}>
                  <p className="flex items-start gap-2 text-body text-ink">
                    <TriangleAlert aria-hidden className="mt-1 size-5 shrink-0 text-danger" />
                    {t("upload.error")}
                  </p>
                  {lastFileRef.current ? (
                    <Button size="sm" variant="secondary" disabled={loading !== null} onClick={() => lastFileRef.current && void readDocument(lastFileRef.current)}>
                      <RotateCcw aria-hidden />
                      {t("actions.tryAgain")}
                    </Button>
                  ) : null}
                </div>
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
            <div role="status" aria-busy="true" className={cn(BOT_CARD, "flex w-full flex-col gap-2.5")}>
              <span className="text-small font-semibold text-primary">{t(loading === "document" ? "upload.reading" : "ask.thinking")}</span>
              <Skeleton className="h-4 w-full rounded-full" />
              <Skeleton className="h-4 w-2/3 rounded-full" />
            </div>
          </div>
        ) : null}
      </div>

      {error ? (
        <p role="alert" className="mx-4 mb-2 rounded-btn bg-danger-soft px-3 py-2 text-caption font-medium text-danger">
          {t(error)}
        </p>
      ) : null}
      {voice.listening ? (
        <p role="status" className="mx-4 mb-2 text-caption font-semibold text-primary">
          {t("ask.listening")}
        </p>
      ) : null}

      <div className="flex items-center gap-1.5 border-t border-line bg-surface p-2">
        <Button variant="ghost" size="icon" aria-label={t("chat.attach")} disabled={loading !== null} onClick={() => fileInputRef.current?.click()}>
          <Paperclip aria-hidden />
        </Button>
        <input ref={fileInputRef} type="file" accept="image/*" className="hidden" onChange={handleFileChange} />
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
        {voice.supported ? (
          <button
            type="button"
            onClick={voice.toggle}
            aria-pressed={voice.listening}
            aria-label={voice.listening ? t("ask.micStop") : t("ask.mic")}
            className={cn(
              "grid size-12 shrink-0 place-items-center rounded-full border transition-colors",
              voice.listening ? "border-danger bg-danger-soft text-danger" : "border-primary-line bg-primary-soft text-primary",
            )}
          >
            {voice.listening ? <MicOff aria-hidden className="size-5" /> : <Mic aria-hidden className="size-5" />}
          </button>
        ) : null}
        <button
          type="button"
          onClick={handleSend}
          disabled={loading !== null || input.trim().length === 0}
          aria-label={t("ask.send")}
          className="grid size-12 shrink-0 place-items-center rounded-full bg-primary text-white transition-colors hover:bg-primary-hover disabled:opacity-50"
        >
          <SendHorizontal aria-hidden className="size-5" />
        </button>
      </div>
      {!voice.supported ? <p className="border-t border-line bg-surface px-4 py-2 text-caption text-muted">{t("ask.micUnsupported")}</p> : null}
    </div>
  );
});
