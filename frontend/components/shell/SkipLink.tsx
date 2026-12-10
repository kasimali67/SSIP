"use client";

import { useLanguage } from "@/lib/LanguageContext";

export function SkipLink() {
  const { t } = useLanguage();
  return (
    <a
      href="#content"
      className="sr-only z-[80] rounded-btn bg-primary px-4 py-3 font-bold text-white focus:not-sr-only focus:fixed focus:left-4 focus:top-4"
    >
      {t("shell.skip")}
    </a>
  );
}
