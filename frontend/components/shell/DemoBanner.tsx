"use client";

import { FlaskConical } from "lucide-react";

import { translate, type Lang } from "@/lib/i18n/dictionaries";
import { useLanguage } from "@/lib/LanguageContext";
import { cn } from "@/lib/utils";

/**
 * On every screen, never dismissible: anyone watching the demo must always know
 * this is a sandbox, not a government website, and that no money is charged.
 * Phones get the one-line version (it wraps at A+ / A++, never clips).
 */
export function DemoBanner({ className, lang: forced }: { className?: string; lang?: Lang }) {
  const { lang: current } = useLanguage();
  const lang = forced ?? current;
  const t = (key: "demo.tag" | "demo.bannerShort" | "demo.bannerLong") => translate(lang, key);
  return (
    <div
      role="note"
      lang={lang}
      aria-label={t("demo.tag")}
      className={cn("border-y border-accent-line bg-accent-soft text-ink", className)}
    >
      <p className="mx-auto flex max-w-page items-center gap-2 px-4 py-2 text-caption font-medium md:justify-center md:px-6 md:text-small">
        <FlaskConical aria-hidden className="size-5 shrink-0 text-accent-ink" />
        <span className="md:hidden">{t("demo.bannerShort")}</span>
        <span className="hidden md:inline">{t("demo.bannerLong")}</span>
      </p>
    </div>
  );
}
