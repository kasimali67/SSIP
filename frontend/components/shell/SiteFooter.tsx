"use client";

import { Gauge, Github, RotateCcw } from "lucide-react";
import Link from "next/link";

import { InstallAppButton } from "@/components/shell/PwaSetup";
import { useFeatures } from "@/lib/features";
import { useLanguage } from "@/lib/LanguageContext";
import { resetDemo } from "@/lib/resetDemo";

export const GITHUB_URL = "https://github.com/kasimali67/SSIP";

const LINK_CLASS =
  "inline-flex min-h-12 items-center gap-2 self-start rounded-tile font-semibold text-primary underline-offset-4 hover:underline md:self-auto";

export function SiteFooter() {
  const { t } = useLanguage();
  const { profile, features } = useFeatures();
  const showReset = profile === "demo" && features.demo_mode;

  return (
    <footer className="no-print mt-16 border-t border-line py-10 text-small text-muted md:mt-20">
      <div className="page flex flex-col gap-4 md:flex-row md:flex-wrap md:items-center md:justify-between md:gap-6">
        <p>{t("footer.poc")}</p>
        <p>{t("footer.demo")}</p>
        <div className="flex flex-col gap-1 md:flex-row md:items-center md:gap-6">
          <InstallAppButton />
          {showReset ? (
            <button type="button" onClick={resetDemo} title={t("footer.resetDemoHint")} className={LINK_CLASS}>
              <RotateCcw aria-hidden className="size-5" />
              {t("footer.resetDemo")}
            </button>
          ) : null}
          {features.impact ? (
            <Link href="/impact" className={LINK_CLASS}>
              <Gauge aria-hidden className="size-5" />
              {t("footer.impact")}
            </Link>
          ) : null}
          <a href={GITHUB_URL} target="_blank" rel="noreferrer" className={LINK_CLASS}>
            <Github aria-hidden className="size-5" />
            {t("footer.github")}
          </a>
        </div>
      </div>
    </footer>
  );
}
