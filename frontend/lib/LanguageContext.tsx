"use client";

/**
 * Language selection.
 * - t(key, vars?): label in the selected language (falls back to English)
 * - tEn(key, vars?): English label, used for the smaller secondary line
 * - chosen: false until the person picks a language in the full-screen picker
 * - keeps <html lang> in sync so fonts and screen readers switch script
 *
 * The selection lives in localStorage, read through useSyncExternalStore so the
 * server render (English) and the first client render never mismatch.
 */
import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useSyncExternalStore,
  type ReactNode,
} from "react";

import {
  LANGS,
  translate,
  type Lang,
  type TranslateVars,
  type TranslationKey,
} from "@/lib/i18n/dictionaries";

export const LANGUAGE_STORAGE_KEY = "preferred-language";
const listeners = new Set<() => void>();
let memoryLang: Lang | null = null; // used when localStorage is unavailable

function readStored(): Lang | null {
  try {
    const saved = window.localStorage.getItem(LANGUAGE_STORAGE_KEY);
    if (LANGS.includes(saved as Lang)) return saved as Lang;
  } catch {
    /* fall through to in-memory value */
  }
  return memoryLang;
}

function writeLang(next: Lang): void {
  memoryLang = next;
  try {
    window.localStorage.setItem(LANGUAGE_STORAGE_KEY, next);
  } catch {
    /* selection still applies for this visit */
  }
  document.documentElement.classList.remove("needs-lang");
  listeners.forEach((listener) => listener());
}

function subscribe(listener: () => void): () => void {
  listeners.add(listener);
  window.addEventListener("storage", listener);
  return () => {
    listeners.delete(listener);
    window.removeEventListener("storage", listener);
  };
}

// "server" = rendering on the server or before hydration; "none" = nothing chosen yet.
type StoredSnapshot = Lang | "none" | "server";
const getSnapshot = (): StoredSnapshot => readStored() ?? "none";
const getServerSnapshot = (): StoredSnapshot => "server";

type LanguageContextValue = {
  lang: Lang;
  /** True once hydrated and a language has been chosen (or remembered). */
  chosen: boolean;
  /** True after hydration (safe to show client-only UI). */
  ready: boolean;
  setLang: (lang: Lang) => void;
  t: (key: TranslationKey, vars?: TranslateVars) => string;
  tEn: (key: TranslationKey, vars?: TranslateVars) => string;
};

const LanguageContext = createContext<LanguageContextValue | null>(null);

export function LanguageProvider({ children }: { children: ReactNode }) {
  const stored = useSyncExternalStore(subscribe, getSnapshot, getServerSnapshot);
  const ready = stored !== "server";
  const lang: Lang = stored === "server" || stored === "none" ? "en" : stored;
  const chosen = ready && stored !== "none";
  const setLang = useCallback((next: Lang) => writeLang(next), []);

  useEffect(() => {
    document.documentElement.lang = lang;
  }, [lang]);

  const value = useMemo<LanguageContextValue>(
    () => ({
      lang,
      chosen,
      ready,
      setLang,
      t: (key, vars) => translate(lang, key, vars),
      tEn: (key, vars) => translate("en", key, vars),
    }),
    [lang, chosen, ready, setLang],
  );

  return <LanguageContext.Provider value={value}>{children}</LanguageContext.Provider>;
}

export function useLanguage(): LanguageContextValue {
  const context = useContext(LanguageContext);
  if (!context) throw new Error("useLanguage must be used inside <LanguageProvider>");
  return context;
}
