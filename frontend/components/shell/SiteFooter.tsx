"use client";

import { Github } from "lucide-react";

import { useLanguage } from "@/lib/LanguageContext";

export const GITHUB_URL = "https://github.com/kasimali67/SSIP";

export function SiteFooter() {
  const { t } = useLanguage();
  return (
    <footer className="no-print mt-16 border-t border-line py-10 text-small text-muted md:mt-20">
      <div className="page flex flex-col gap-4 md:flex-row md:flex-wrap md:items-center md:justify-between md:gap-6">
        <p>{t("footer.poc")}</p>
        <p>{t("footer.demo")}</p>
        <a
          href={GITHUB_URL}
          target="_blank"
          rel="noreferrer"
          className="inline-flex min-h-12 items-center gap-2 self-start rounded-tile font-semibold text-primary underline-offset-4 hover:underline md:self-auto"
        >
          <Github aria-hidden className="size-5" />
          {t("footer.github")}
        </a>
      </div>
    </footer>
  );
}
