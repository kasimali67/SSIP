"use client";

import type { ElementType } from "react";

import type { TranslationKey } from "@/lib/i18n/dictionaries";
import { useLanguage } from "@/lib/LanguageContext";
import { cn } from "@/lib/utils";

type Props = {
  k: TranslationKey;
  as?: ElementType;
  htmlFor?: string;
  className?: string;
};

/**
 * Label in the chosen language, with a smaller English line under it when the
 * page is in Hindi or Gujarati (many CSC operators work in English).
 */
export function BilingualText({ k, as: Tag = "span", htmlFor, className }: Props) {
  const { lang, t, tEn } = useLanguage();
  return (
    <Tag htmlFor={htmlFor} className={cn("flex flex-col", className)}>
      <span className="text-body font-semibold text-ink">{t(k)}</span>
      {lang !== "en" ? (
        <span lang="en" className="text-caption text-muted">
          {tEn(k)}
        </span>
      ) : null}
    </Tag>
  );
}
