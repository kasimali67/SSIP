"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

import { LanguagePill } from "@/components/shell/LanguagePill";
import { TextSizeToggle } from "@/components/shell/TextSizeToggle";
import { Wordmark } from "@/components/shell/Wordmark";
import { useFeatures } from "@/lib/features";
import type { TranslationKey } from "@/lib/i18n/dictionaries";
import { useLanguage } from "@/lib/LanguageContext";
import { cn } from "@/lib/utils";

type NavItem = { href: string; key: TranslationKey };

/** The only header in the app. Phones: wordmark, text size, language pill. Desktop adds the nav. */
export function SiteHeader() {
  const { t } = useLanguage();
  const { features } = useFeatures();
  const pathname = usePathname();

  const items: NavItem[] = [{ href: "/#services", key: "nav.services" }];
  // Round 2 adds two more links; "How it works" then stays on the home page only, so the nav fits.
  if (!features.eligibility || !features.tracker) items.push({ href: "/#how", key: "nav.howItWorks" });
  if (features.chat) items.push({ href: "/ask", key: "nav.ask" });
  if (features.eligibility) items.push({ href: "/eligibility", key: "nav.eligibility" });
  if (features.tracker) items.push({ href: "/track", key: "nav.track" });

  return (
    <header className="sticky top-0 z-40 border-b border-line bg-surface">
      <div className="page flex min-h-16 items-center gap-2 py-2 md:min-h-20 md:gap-6">
        <Wordmark className="mr-auto lg:mr-2" />
        <nav aria-label={t("nav.main")} className="mr-auto hidden items-center gap-1 lg:flex">
          {items.map((item) => {
            const active = !item.href.includes("#") && pathname.startsWith(item.href);
            return (
              <Link
                key={item.href}
                href={item.href}
                aria-current={active ? "page" : undefined}
                className={cn(
                  "inline-flex min-h-12 items-center whitespace-nowrap rounded-mark px-3 text-[1.0625rem] font-semibold text-ink transition-colors hover:bg-surface-2",
                  active && "bg-primary-soft text-primary hover:bg-primary-soft",
                )}
              >
                {t(item.key)}
              </Link>
            );
          })}
        </nav>
        <TextSizeToggle />
        <LanguagePill />
      </div>
    </header>
  );
}
