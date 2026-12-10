/**
 * UI dictionaries. English (en.ts) is the source of truth; hi.ts and gu.ts are
 * typed against it. Hindi and Gujarati need a native review before the demo.
 */
import { en, type Dictionary, type TranslationKey } from "./en";
import { gu } from "./gu";
import { hi } from "./hi";

export type { Dictionary, TranslationKey };

export type Lang = "en" | "hi" | "gu";
export const LANGS: readonly Lang[] = ["gu", "hi", "en"];

export const dictionaries: Record<Lang, Dictionary> = { en, hi, gu };

/** Shown in their own script so people recognise their language. */
export const NATIVE_LANGUAGE_NAMES: Record<Lang, string> = { en: "English", hi: "हिन्दी", gu: "ગુજરાતી" };
/** Short label for the language pill on phones. */
export const SHORT_LANGUAGE_NAMES: Record<Lang, string> = { en: "EN", hi: "हिं", gu: "ગુજ" };
/** Glyph tile in the language picker. */
export const LANGUAGE_GLYPHS: Record<Lang, string> = { en: "En", hi: "हि", gu: "ગુ" };
/** One-line sample in each language, written in that language (not translated). */
export const LANGUAGE_SAMPLES: Record<Lang, string> = {
  en: "Simple help in English",
  hi: "अपनी भाषा में आसान मदद", // TODO native review
  gu: "આપણી ભાષામાં સરળ મદદ", // TODO native review
};
/** BCP 47 tags for speech and dates. */
export const LOCALE_TAGS: Record<Lang, string> = { en: "en-IN", hi: "hi-IN", gu: "gu-IN" };

export type TranslateVars = Record<string, string | number>;

export function translate(lang: Lang, key: TranslationKey, vars?: TranslateVars): string {
  const template = dictionaries[lang][key] ?? dictionaries.en[key];
  if (!vars) return template;
  return template.replace(/\{(\w+)\}/g, (match, name: string) =>
    name in vars ? String(vars[name]) : match,
  );
}
