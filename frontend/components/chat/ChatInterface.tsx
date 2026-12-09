"use client";

import {
  forwardRef,
  useCallback,
  useEffect,
  useImperativeHandle,
  useRef,
  useState,
  type ChangeEvent,
  type DragEvent,
  type KeyboardEvent as ReactKeyboardEvent,
} from "react";
import {
  CircleCheck,
  Mic,
  Paperclip,
  Send,
  ShieldCheck,
  TriangleAlert,
  UploadCloud,
} from "lucide-react";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { queryRag } from "@/lib/api";

export type OcrFields = {
  name: string;
  dob: string;
  idNumber: string;
};

export type BotContent =
  | { type: "text"; text: string; sources?: string[] }
  | { type: "uploadPrompt" }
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

const MOCK_OCR: OcrFields = {
  name: "Ramesh Kumar Patel",
  dob: "15/08/1985",
  idNumber: "XXXX-XXXX-4821",
};

const MOCK_CONFIDENCES: Record<keyof OcrFields, number> = {
  name: 0.93,
  dob: 0.71,
  idNumber: 0.96,
};

const LOW_CONFIDENCE = 0.75;
const OTP_LENGTH = 6;

const DEMO_ADDRESS = "12, Gandhi Nagar, Ahmedabad, Gujarat - 380001";

const CARD =
  "max-w-[85%] rounded-2xl border border-slate-200 bg-white shadow-sm border-t-4 border-t-blue-600";

function id(): string {
  // Try to use crypto if available, otherwise fallback to Math.random
  if (typeof crypto !== 'undefined' && crypto.randomUUID) {
    return crypto.randomUUID();
  }
  return Math.random().toString(36).substring(2, 15);
}

function initialMessages(): ChatMessage[] {
  return [
    {
      id: id(),
      role: "bot",
      content: {
        type: "text",
        text: "Hi! Ask me about a government service, for example \u201cWhat documents do I need for a new PAN card?\u201d",
      },
    },
  ];
}

interface SpeechRecognitionEventLike {
  results: ArrayLike<ArrayLike<{ transcript: string }>>;
}

interface SpeechRecognitionInstance {
  lang: string;
  interimResults: boolean;
  continuous: boolean;
  start: () => void;
  stop: () => void;
  onresult: ((event: SpeechRecognitionEventLike) => void) | null;
  onend: (() => void) | null;
  onerror: (() => void) | null;
}

type SpeechRecognitionConstructor = new () => SpeechRecognitionInstance;

function createSpeechRecognition(): SpeechRecognitionInstance | null {
  if (typeof window === "undefined") {
    return null;
  }
  const scope = window as unknown as {
    SpeechRecognition?: SpeechRecognitionConstructor;
    webkitSpeechRecognition?: SpeechRecognitionConstructor;
  };
  const Constructor = scope.SpeechRecognition ?? scope.webkitSpeechRecognition;
  return Constructor ? new Constructor() : null;
}

function UploadPrompt({ onFile }: { onFile: (file: File) => void }) {
  const inputRef = useRef<HTMLInputElement>(null);

  function handleDrop(event: DragEvent<HTMLDivElement>) {
    event.preventDefault();
    const dropped = event.dataTransfer.files.item(0);
    if (dropped) {
      onFile(dropped);
    }
  }

  function handleChange(event: ChangeEvent<HTMLInputElement>) {
    const chosen = event.target.files?.item(0);
    if (chosen) {
      onFile(chosen);
    }
    event.target.value = "";
  }

  return (
    <div className="space-y-2">
      <div
        role="button"
        tabIndex={0}
        onClick={() => inputRef.current?.click()}
        onKeyDown={(event) => {
          if (event.key === "Enter" || event.key === " ") {
            inputRef.current?.click();
          }
        }}
        onDragOver={(event) => event.preventDefault()}
        onDrop={handleDrop}
        className="flex cursor-pointer flex-col items-center justify-center gap-1 rounded-xl border-2 border-dashed border-slate-300 bg-white p-6 text-center hover:border-blue-600"
      >
        <UploadCloud className="h-7 w-7 text-slate-500" />
        <p className="text-sm font-medium text-slate-700">
          Drop a document here or click to upload
        </p>
        <p className="text-xs text-slate-500">PNG, JPG or PDF</p>
      </div>
      <input
        ref={inputRef}
        type="file"
        accept="image/*,.pdf"
        className="hidden"
        onChange={handleChange}
      />
    </div>
  );
}

function OcrResultCard({ onConfirm }: { onConfirm: () => void }) {
  const [fields, setFields] = useState<OcrFields>(MOCK_OCR);

  function updateField(key: keyof OcrFields, value: string) {
    setFields((current) => ({ ...current, [key]: value }));
  }

  return (
    <div className={`${CARD} space-y-3 px-4 py-3`}>
      <p className="text-sm font-medium text-slate-700">
        I read these details from your document. Check and correct them.
      </p>
      {(Object.keys(fields) as Array<keyof OcrFields>).map((key) => {
        const confidence = MOCK_CONFIDENCES[key];
        const low = confidence < LOW_CONFIDENCE;
        return (
          <div key={key} className="space-y-1">
            <div className="flex items-center justify-between">
              <span className="text-xs font-semibold uppercase text-slate-500">
                {key === "name" ? "Full name" : key === "dob" ? "Date of birth" : "ID number"}
              </span>
              <span
                className={`inline-flex items-center gap-1 rounded-full border px-2 py-0.5 font-mono text-xs tracking-wider ${
                  low
                    ? "border-amber-400 bg-amber-50 text-amber-700"
                    : "border-emerald-600 bg-emerald-50 text-emerald-700"
                }`}
              >
                {low ? <TriangleAlert className="h-3 w-3" /> : null}
                {Math.round(confidence * 100)}%
              </span>
            </div>
            <Input
              value={fields[key]}
              inputMode={key === "idNumber" ? "numeric" : "text"}
              onChange={(event) => updateField(key, event.target.value)}
              className={
                low
                  ? "border-amber-400 bg-white text-slate-900"
                  : "bg-white text-slate-900"
              }
            />
          </div>
        );
      })}
      <Button
        type="button"
        className="w-full rounded-xl bg-blue-600 font-medium text-white transition-all hover:bg-blue-700"
        onClick={onConfirm}
      >
        Confirm
      </Button>
    </div>
  );
}

function DigiLockerCard({
  onMatch,
  onMismatch,
}: {
  onMatch: () => void;
  onMismatch: () => void;
}) {
  const [digits, setDigits] = useState<string[]>(Array(OTP_LENGTH).fill(""));
  const inputs = useRef<Array<HTMLInputElement | null>>([]);
  const ready = digits.every((digit) => digit !== "");

  function setDigit(index: number, value: string) {
    const digit = value.replace(/\D/g, "").slice(-1);
    setDigits((current) => current.map((d, i) => (i === index ? digit : d)));
    if (digit && index < OTP_LENGTH - 1) {
      inputs.current[index + 1]?.focus();
    }
  }

  function handleKeyDown(index: number, event: ReactKeyboardEvent<HTMLInputElement>) {
    if (event.key === "Backspace" && digits[index] === "" && index > 0) {
      inputs.current[index - 1]?.focus();
    }
  }

  return (
    <div className={`${CARD} space-y-3 px-4 py-3`}>
      <div className="flex items-center gap-2">
        <ShieldCheck className="h-5 w-5 text-blue-600" />
        <p className="text-sm font-medium text-slate-800">DigiLocker verification</p>
      </div>
      <p className="text-sm text-slate-600">
        Enter the 6-digit OTP shown in your DigiLocker app.
      </p>
      <div className="flex justify-center gap-2">
        {digits.map((digit, index) => (
          <Input
            key={index}
            ref={(el) => {
              inputs.current[index] = el;
            }}
            value={digit}
            inputMode="numeric"
            maxLength={1}
            onChange={(event) => setDigit(index, event.target.value)}
            onKeyDown={(event) => handleKeyDown(index, event)}
            className="h-14 w-12 rounded-lg border-slate-300 bg-white text-center text-xl font-bold text-slate-900 focus:ring-blue-600"
          />
        ))}
      </div>
      <div className="flex gap-2">
        <Button
          type="button"
          className="flex-1 rounded-xl bg-blue-600 font-medium text-white transition-all hover:bg-blue-700"
          disabled={!ready}
          onClick={onMatch}
        >
          Simulate Match
        </Button>
        <Button
          type="button"
          variant="outline"
          className="flex-1 rounded-xl border-slate-300 text-slate-600 hover:bg-slate-100"
          disabled={!ready}
          onClick={onMismatch}
        >
          Simulate Mismatch
        </Button>
      </div>
    </div>
  );
}

function ReceiptCard({ urn }: { urn: string }) {
  return (
    <div className={`${CARD} flex items-start gap-3 px-4 py-4`}>
      <CircleCheck className="mt-0.5 h-6 w-6 shrink-0 text-emerald-600" />
      <div>
        <p className="font-semibold text-emerald-700">Request submitted</p>
        <p className="mt-1 text-sm text-slate-500">Your update request number is:</p>
        <p className="mt-1 rounded-md border border-emerald-600 bg-emerald-50 px-2 py-1 font-mono tracking-wider text-emerald-700">
          {urn}
        </p>
      </div>
    </div>
  );
}

export const ChatInterface = forwardRef<ChatHandle>(function ChatInterface(
  _props,
  ref,
) {
  const [messages, setMessages] = useState<ChatMessage[]>(initialMessages);
  const [input, setInput] = useState("");
  const [listening, setListening] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const fileInputRef = useRef<HTMLInputElement>(null);
  const recognitionRef = useRef<SpeechRecognitionInstance | null>(null);
  const endRef = useRef<HTMLDivElement>(null);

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
        const response = await queryRag(question, "en");
        appendBot({
          type: "text",
          text: response.answer,
          sources: response.sources,
        });
      } catch (cause) {
        setError(
          cause instanceof Error
            ? cause.message
            : "The assistant is unavailable right now. Try again in a minute.",
        );
      } finally {
        setLoading(false);
      }
    },
    [appendBot],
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

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, loading]);

  function handleFile(file: File) {
    appendUser(`Attached: ${file.name}`);
    appendBot({ type: "ocrResult" });
  }

  function handleSend() {
    const trimmed = input.trim();
    if (!trimmed) {
      return;
    }
    appendUser(trimmed);
    setInput("");
    void ask(trimmed);
  }

  function handleDigilockerMatch() {
    const demoUrn = `DEMO-2026-${Math.random().toString(16).slice(2, 6).toUpperCase()}`;
    appendBot({ type: "receipt", urn: demoUrn });
  }

  function handleFileChange(event: ChangeEvent<HTMLInputElement>) {
    const chosen = event.target.files?.item(0);
    if (chosen) {
      handleFile(chosen);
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
      setError("Speech recognition is not supported in this browser.");
      return;
    }
    recognition.lang = "en-IN";
    recognition.interimResults = false;
    recognition.continuous = false;
    recognition.onresult = (event) => {
      const transcript = event.results[0]?.[0]?.transcript ?? "";
      if (transcript) {
        setInput((current) => (current ? `${current} ${transcript}` : transcript));
      }
    };
    recognition.onend = () => setListening(false);
    recognition.onerror = () => setListening(false);
    recognitionRef.current = recognition;
    recognition.start();
    setListening(true);
  }

  return (
    <div className="glass-panel flex h-[70vh] min-w-0 flex-col overflow-hidden">
      <div className="flex-1 space-y-4 overflow-y-auto p-4">
        {messages.map((message) => {
          if (message.role === "user") {
            return (
              <div key={message.id} className="flex justify-end">
                <div className="max-w-[75%] rounded-2xl rounded-tr-sm bg-blue-600 px-4 py-2 text-sm text-white shadow-sm">
                  {message.text}
                </div>
              </div>
            );
          }

          if (message.content.type === "text") {
            return (
              <div key={message.id} className="flex justify-start">
                <div className="max-w-[85%] rounded-2xl rounded-tl-sm border border-slate-200 bg-white px-4 py-3 text-sm text-slate-800 shadow-sm">
                  <p className="whitespace-pre-wrap">{message.content.text}</p>
                  {message.content.sources && message.content.sources.length > 0 ? (
                    <ul className="mt-2 space-y-1 border-t border-slate-200 pt-2 text-xs text-slate-500">
                      {message.content.sources.map((source) => (
                        <li key={source}>Source: {source}</li>
                      ))}
                    </ul>
                  ) : null}
                </div>
              </div>
            );
          }

          if (message.content.type === "uploadPrompt") {
            return (
              <div key={message.id} className="flex justify-start">
                <div className="max-w-[85%] rounded-2xl rounded-tl-sm border border-slate-200 bg-white px-4 py-3 shadow-sm">
                  <UploadPrompt onFile={handleFile} />
                </div>
              </div>
            );
          }

          if (message.content.type === "ocrResult") {
            return (
              <div key={message.id} className="flex justify-start">
                <OcrResultCard onConfirm={() => appendBot({ type: "digilocker" })} />
              </div>
            );
          }

          if (message.content.type === "digilocker") {
            return (
              <div key={message.id} className="flex justify-start">
                <DigiLockerCard
                  onMatch={handleDigilockerMatch}
                  onMismatch={() =>
                    appendBot({
                      type: "text",
                      text: "Some details do not match the official record. Please correct them and try again.",
                    })
                  }
                />
              </div>
            );
          }

          return (
            <div key={message.id} className="flex justify-start">
              <ReceiptCard urn={message.content.urn} />
            </div>
          );
        })}

        {loading ? (
          <div className="flex justify-start">
            <div className="max-w-[85%] rounded-2xl rounded-tl-sm border border-slate-200 bg-white px-4 py-3 text-sm text-slate-500 shadow-sm">
              Thinking…
            </div>
          </div>
        ) : null}

        <div ref={endRef} />
      </div>

      {error ? (
        <p className="px-4 pb-1 text-xs text-destructive">{error}</p>
      ) : null}

      <div className="sticky bottom-0 z-10 pb-2 pt-2">
        <div className="mx-4 mb-4 flex items-center gap-1 rounded-full border border-slate-300 bg-white p-2 shadow-sm focus-within:border-blue-600">
          <Button
            type="button"
            variant="ghost"
            size="icon"
            aria-label="Attach a document"
            onClick={() => fileInputRef.current?.click()}
          >
            <Paperclip className="h-5 w-5 text-slate-500" />
          </Button>
          <input
            ref={fileInputRef}
            type="file"
            accept="image/*,.pdf"
            className="hidden"
            onChange={handleFileChange}
          />
          <Input
            value={input}
            onChange={(event) => setInput(event.target.value)}
            onKeyDown={(event) => {
              if (event.key === "Enter") {
                handleSend();
              }
            }}
            placeholder="Ask about a government service…"
            className="flex-1 rounded-full border-0 bg-transparent text-slate-900 shadow-none placeholder:text-slate-400 focus-visible:ring-0"
          />
          <Button
            type="button"
            variant="ghost"
            size="icon"
            aria-label="Voice input"
            onClick={toggleMic}
            className={listening ? "animate-pulse bg-red-100 text-red-600" : ""}
          >
            <Mic className="h-5 w-5" />
          </Button>
          <Button
            type="button"
            size="icon"
            aria-label="Send"
            disabled={input.trim().length === 0}
            onClick={handleSend}
            className="rounded-full bg-blue-600 text-white transition-all hover:bg-blue-700"
          >
            <Send className="h-5 w-5" />
          </Button>
        </div>
      </div>
    </div>
  );
});
