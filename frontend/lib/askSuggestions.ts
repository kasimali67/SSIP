import type { Lang, TranslationKey } from "@/lib/i18n/dictionaries";

/**
 * Question chips on the Ask page, per language. Each chip has a saved demo answer
 * (backend/scripts/record_demo_cache.py), and backend/tests/test_demo_story.py reads this
 * file to keep the two lists identical.
 *
 * Hindi shows no fee chip: its recorded answer called the Antyodaya category by a wrong
 * Hindi word, so that answer was removed (docs/DECISIONS.md, 2026-12-17). The dictionary
 * key stays, because every language must define every key.
 */
export const ASK_SUGGESTIONS: Record<Lang, readonly TranslationKey[]> = {
  en: ["ask.suggest.1", "ask.suggest.2", "ask.suggest.3"],
  hi: ["ask.suggest.1", "ask.suggest.2"],
  gu: ["ask.suggest.1", "ask.suggest.2", "ask.suggest.3"],
};
