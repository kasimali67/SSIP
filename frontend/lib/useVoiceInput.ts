"use client";

import { useCallback, useEffect, useRef, useState, useSyncExternalStore } from "react";

import { LOCALE_TAGS, type Lang } from "@/lib/i18n/dictionaries";
import { createSpeechRecognition, type SpeechRecognitionInstance } from "@/lib/speech";

const noopSubscribe = () => () => undefined;

function hasRecognition(): boolean {
  const scope = window as unknown as { SpeechRecognition?: unknown; webkitSpeechRecognition?: unknown };
  return Boolean(scope.SpeechRecognition ?? scope.webkitSpeechRecognition);
}

/**
 * Browser speech-to-text in the chosen language (en-IN / hi-IN / gu-IN).
 * `supported` is false on the server and in browsers without SpeechRecognition,
 * so the mic button can be hidden and a typing tip shown instead.
 */
export function useVoiceInput(lang: Lang, onText: (text: string) => void) {
  const supported = useSyncExternalStore(noopSubscribe, hasRecognition, () => false);
  const [listening, setListening] = useState(false);
  const recognitionRef = useRef<SpeechRecognitionInstance | null>(null);
  const onTextRef = useRef(onText);

  useEffect(() => {
    onTextRef.current = onText;
  }, [onText]);

  useEffect(() => () => recognitionRef.current?.stop(), []);

  const toggle = useCallback(() => {
    if (recognitionRef.current && listening) {
      recognitionRef.current.stop();
      return;
    }
    const recognition = createSpeechRecognition();
    if (!recognition) return;
    recognition.lang = LOCALE_TAGS[lang];
    recognition.interimResults = false;
    recognition.continuous = false;
    recognition.onresult = (event) => {
      const transcript = event.results[0]?.[0]?.transcript ?? "";
      if (transcript) onTextRef.current(transcript);
    };
    recognition.onend = () => {
      setListening(false);
      recognitionRef.current = null;
    };
    recognition.onerror = () => {
      setListening(false);
      recognitionRef.current = null;
    };
    recognitionRef.current = recognition;
    setListening(true);
    recognition.start();
  }, [lang, listening]);

  return { supported, listening, toggle };
}
