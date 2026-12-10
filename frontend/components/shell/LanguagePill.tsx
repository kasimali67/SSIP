"use client";

import { Check, ChevronDown, Languages } from "lucide-react";

import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { LANGS, LANGUAGE_SAMPLES, NATIVE_LANGUAGE_NAMES, SHORT_LANGUAGE_NAMES } from "@/lib/i18n/dictionaries";
import { useLanguage } from "@/lib/LanguageContext";

/** Always in the app bar: 48px, primary-soft. Phones show the short native label ("ગુજ"). */
export function LanguagePill() {
  const { lang, setLang, t } = useLanguage();
  return (
    <DropdownMenu>
      <DropdownMenuTrigger
        aria-label={t("nav.languageCurrent", { name: NATIVE_LANGUAGE_NAMES[lang] })}
        className="inline-flex h-12 shrink-0 items-center gap-1.5 rounded-full border border-primary-line bg-primary-soft pl-2.5 pr-3 text-small font-bold text-primary transition-colors hover:border-primary"
      >
        <Languages aria-hidden className="size-5" />
        <span lang={lang} className="lg:hidden">
          {SHORT_LANGUAGE_NAMES[lang]}
        </span>
        <span lang={lang} className="hidden lg:inline">
          {NATIVE_LANGUAGE_NAMES[lang]}
        </span>
        <ChevronDown aria-hidden className="pill-chevron size-4" />
      </DropdownMenuTrigger>
      <DropdownMenuContent align="end" sideOffset={8} className="w-64 p-1.5">
        {LANGS.map((code) => (
          <DropdownMenuItem
            key={code}
            lang={code}
            onSelect={() => setLang(code)}
            className="min-h-14 cursor-pointer gap-3 rounded-tile px-3 py-2"
          >
            <span className="flex flex-1 flex-col">
              <span className="text-body font-bold text-ink">{NATIVE_LANGUAGE_NAMES[code]}</span>
              <span className="text-caption text-muted">{LANGUAGE_SAMPLES[code]}</span>
            </span>
            {code === lang ? <Check aria-hidden className="size-5 text-primary" /> : null}
          </DropdownMenuItem>
        ))}
      </DropdownMenuContent>
    </DropdownMenu>
  );
}
