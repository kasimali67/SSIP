"use client";

import { useCallback, useEffect, useRef, useState } from "react";

import { ApiError, textToSpeech } from "@/lib/api";
import { useFeatures } from "@/lib/features";
import { LOCALE_TAGS, type Lang } from "@/lib/i18n/dictionaries";

function browserVoiceFor(lang: Lang, voices: SpeechSynthesisVoice[]): SpeechSynthesisVoice | undefined {
  const tag = LOCALE_TAGS[lang].toLowerCase();
  const base = tag.split("-")[0];
  const normalised = (voice: SpeechSynthesisVoice) => voice.lang.toLowerCase().replace("_", "-");
  return voices.find((voice) => normalised(voice) === tag) ?? voices.find((voice) => normalised(voice).startsWith(base));
}

/**
 * "Read aloud" for one answer.
 * - demo profile: the browser's speechSynthesis, only if it has a voice for the language
 *   (otherwise `available` is false and the button is hidden);
 * - full profile with the sarvam_voice feature: Sarvam text-to-speech through the backend,
 *   falling back to the browser when it fails.
 */
export function useReadAloud(lang: Lang) {
  const { profile, features } = useFeatures();
  const useSarvam = profile === "full" && features.sarvam_voice;
  const [voices, setVoices] = useState<SpeechSynthesisVoice[]>([]);
  const [speaking, setSpeaking] = useState(false);
  const audioRef = useRef<HTMLAudioElement | null>(null);
  const hasSynthesis = typeof window !== "undefined" && "speechSynthesis" in window;

  useEffect(() => {
    if (!("speechSynthesis" in window)) return;
    const load = () => setVoices(window.speechSynthesis.getVoices());
    load();
    window.speechSynthesis.addEventListener("voiceschanged", load);
    return () => window.speechSynthesis.removeEventListener("voiceschanged", load);
  }, []);

  const browserVoice = hasSynthesis ? browserVoiceFor(lang, voices) : undefined;
  const available = features.read_aloud && (useSarvam || Boolean(browserVoice));

  const stop = useCallback(() => {
    audioRef.current?.pause();
    audioRef.current = null;
    if ("speechSynthesis" in window) window.speechSynthesis.cancel();
    setSpeaking(false);
  }, []);

  useEffect(() => stop, [stop]);

  const speakWithBrowser = useCallback(
    (text: string) => {
      if (!("speechSynthesis" in window) || !browserVoice) {
        setSpeaking(false);
        return;
      }
      window.speechSynthesis.cancel();
      const utterance = new SpeechSynthesisUtterance(text);
      utterance.lang = LOCALE_TAGS[lang];
      utterance.voice = browserVoice;
      utterance.rate = 0.95;
      utterance.onend = () => setSpeaking(false);
      utterance.onerror = () => setSpeaking(false);
      setSpeaking(true);
      window.speechSynthesis.speak(utterance);
    },
    [browserVoice, lang],
  );

  const speak = useCallback(
    async (text: string) => {
      if (speaking) {
        stop();
        return;
      }
      if (!useSarvam) {
        speakWithBrowser(text);
        return;
      }
      setSpeaking(true);
      try {
        const result = await textToSpeech(text, lang);
        const audio = new Audio(`data:${result.mime_type};base64,${result.audio_base64}`);
        audio.onended = () => setSpeaking(false);
        audio.onerror = () => setSpeaking(false);
        audioRef.current = audio;
        await audio.play();
      } catch (error) {
        // 503 "use_browser_speech" or any other failure: the browser takes over.
        if (!(error instanceof ApiError) || error.status >= 500) speakWithBrowser(text);
        else setSpeaking(false);
      }
    },
    [lang, speakWithBrowser, speaking, stop, useSarvam],
  );

  return { available, speaking, speak, stop };
}
