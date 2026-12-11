"use client";

import {
  ArrowRight,
  BookOpenCheck,
  Camera,
  ChevronRight,
  ClipboardList,
  FileText,
  Gauge,
  ListChecks,
  Lock,
  MessageCircle,
  ShieldCheck,
  Sparkles,
  type LucideIcon,
} from "lucide-react";
import Link from "next/link";
import type { CSSProperties } from "react";

import { IconTile } from "@/components/common/IconTile";
import { Section } from "@/components/common/Section";
import { HeroPhone } from "@/components/home/HeroPhone";
import { SERVICE_ICONS } from "@/components/home/ServiceIcon";
import { BottomActionBar } from "@/components/shell/BottomActionBar";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { useFeatures } from "@/lib/features";
import type { TranslationKey } from "@/lib/i18n/dictionaries";
import { useLanguage } from "@/lib/LanguageContext";
import { SERVICES, documentsNeeded, serviceKeys } from "@/lib/services";

// Faint Gujarati / Devanagari letters behind the desktop hero phone (5% opacity, CSS .hero-glyphs).
const GLYPH_SET = "અકગજતપમરસહवकगजतपमरसहAE".split("");
const GLYPHS = Array.from({ length: 280 }, (_, i) => GLYPH_SET[(i * 7) % GLYPH_SET.length]);

const TRUST: Array<{ icon: LucideIcon; key: TranslationKey }> = [
  { icon: BookOpenCheck, key: "home.trust.rules" },
  { icon: ShieldCheck, key: "home.trust.records" },
  { icon: Lock, key: "home.trust.privacy" },
];

const STEPS: Array<{ icon: LucideIcon; n: 1 | 2 | 3 }> = [
  { icon: Camera, n: 1 },
  { icon: ShieldCheck, n: 2 },
  { icon: BookOpenCheck, n: 3 },
];

function MoreLink({ href, icon, title, body }: { href: string; icon: LucideIcon; title: string; body: string }) {
  return (
    <li>
      <Link
        href={href}
        className="group flex h-full items-start gap-4 rounded-card border border-line bg-surface p-4 shadow-1 transition-[box-shadow,border-color] duration-200 ease-civic hover:border-primary-line hover:shadow-2 md:p-6"
      >
        <IconTile icon={icon} />
        <span className="flex min-w-0 flex-1 flex-col gap-1">
          <span className="type-h3 text-ink">{title}</span>
          <span className="text-small text-muted">{body}</span>
        </span>
        <ChevronRight aria-hidden className="mt-3 size-5 shrink-0 text-muted transition-transform duration-200 ease-civic group-hover:translate-x-0.5" />
      </Link>
    </li>
  );
}

export default function HomePage() {
  const { t, tEn, lang } = useLanguage();
  const { features } = useFeatures();
  const uploadHref = features.camera_upload ? "/upload" : "/#services";

  return (
    <>
      {/* ── Hero ─────────────────────────────────────────── */}
      <div className="relative overflow-hidden">
        <div className="hero-glyphs hidden lg:flex" aria-hidden>
          {GLYPHS.map((glyph, i) => (
            <span key={i}>{glyph}</span>
          ))}
        </div>
        <div className="page relative">
          <section className="grid items-center gap-10 pb-10 pt-8 md:pb-16 md:pt-14 lg:grid-cols-[1.05fr_.95fr] lg:gap-16 lg:pb-[72px]">
            <div className="flex flex-col gap-6">
              <span
                className="enter inline-flex items-center gap-1.5 self-start rounded-full bg-primary-soft px-3 py-1 text-caption font-semibold text-primary"
              >
                <Sparkles aria-hidden className="size-4" />
                {t("home.eyebrow")}
              </span>
              <div className="enter flex flex-col gap-3" style={{ "--i": 1 } as CSSProperties}>
                <h1 className="type-h1 text-ink">{t("home.title")}</h1>
                {lang !== "en" ? (
                  <p lang="en" className="text-small font-medium text-muted">
                    {tEn("home.title")}
                  </p>
                ) : null}
              </div>
              <p className="enter type-lead" style={{ "--i": 2 } as CSSProperties}>
                {t("home.lead")}
              </p>
              {/* Not inside an animated (transformed) element: a transform would trap the fixed mobile bar. */}
              <div className="max-md:contents">
                <BottomActionBar>
                  {features.chat ? (
                    <Button asChild variant="secondary" className="max-md:px-[18px]">
                      <Link href="/ask" aria-label={t("home.ctaAsk")}>
                        <MessageCircle aria-hidden />
                        <span className="hidden md:inline">{t("home.ctaAsk")}</span>
                      </Link>
                    </Button>
                  ) : null}
                  <Button asChild className="max-md:flex-1 md:order-first">
                    <Link href={uploadHref}>
                      <Camera aria-hidden />
                      {t("actions.uploadDocument")}
                    </Link>
                  </Button>
                </BottomActionBar>
              </div>
              <ul style={{ "--i": 3 } as CSSProperties} className="enter flex flex-col gap-x-6 gap-y-2 text-small font-medium text-muted sm:flex-row sm:flex-wrap">
                {TRUST.map(({ icon: Icon, key }) => (
                  <li key={key} className="inline-flex items-center gap-2">
                    <Icon aria-hidden className="size-5 shrink-0 text-primary" />
                    {t(key)}
                  </li>
                ))}
              </ul>
            </div>

            <figure className="relative hidden place-items-center gap-6 lg:grid">
              <div className="hero-glow" aria-hidden />
              <div className="relative">
                <HeroPhone />
              </div>
              <figcaption className="relative text-caption font-medium text-muted">{t("home.phone.caption")}</figcaption>
            </figure>
          </section>
        </div>
      </div>

      {/* ── How it works ─────────────────────────────────── */}
      <Section id="how" tone="surface" title={t("home.how.title")} lead={t("home.how.lead")}>
        <ol className="grid gap-4 md:grid-cols-3 md:gap-6">
          {STEPS.map(({ icon, n }) => (
            <li key={n} className="enter" style={{ "--i": n } as CSSProperties}>
              <Card className="flex h-full gap-4 p-4 md:flex-col md:p-6">
                <IconTile icon={icon} />
                <div className="flex flex-col gap-1 md:gap-2">
                  <h3 className="type-h3 text-ink">
                    <span className="text-primary">{n}</span> · {t(`home.how.${n}.title`)}
                  </h3>
                  <p className="text-small text-muted md:text-body">{t(`home.how.${n}.body`)}</p>
                </div>
              </Card>
            </li>
          ))}
        </ol>
      </Section>

      {/* ── More help (round 2 features) ─────────────────── */}
      {features.eligibility || features.tracker || features.impact ? (
        <Section id="more" title={t("home.more.title")}>
          <ul className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3 lg:gap-6">
            {features.eligibility ? (
              <MoreLink href="/eligibility" icon={ListChecks} title={t("elig.title")} body={t("home.more.elig.body")} />
            ) : null}
            {features.tracker ? (
              <MoreLink href="/track" icon={ClipboardList} title={t("track.title")} body={t("home.more.track.body")} />
            ) : null}
            {features.impact ? (
              <MoreLink href="/impact" icon={Gauge} title={t("impact.title")} body={t("home.more.impact.body")} />
            ) : null}
          </ul>
        </Section>
      ) : null}

      {/* ── Services ─────────────────────────────────────── */}
      <Section id="services" title={t("home.services.title")}>
        <ul className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4 lg:gap-6">
          {SERVICES.map((service, index) => {
            const keys = serviceKeys(service.id);
            return (
              <li key={service.id} className="enter" style={{ "--i": index } as CSSProperties}>
                <Link
                  href={`/services/${service.id}`}
                  className="group flex h-full flex-col gap-4 rounded-card border border-line bg-surface p-4 shadow-1 transition-[box-shadow,border-color] duration-200 ease-civic hover:border-primary-line hover:shadow-2 md:p-6"
                >
                  <div className="flex items-start gap-4 lg:flex-col">
                    <IconTile icon={SERVICE_ICONS[service.icon]} />
                    <div className="flex min-w-0 flex-1 flex-col gap-0.5">
                      <h3 className="type-h3 text-ink">{t(keys.name)}</h3>
                      <p className="text-small text-muted">{t(keys.sub)}</p>
                    </div>
                    <ChevronRight aria-hidden className="mt-3 size-5 shrink-0 text-muted lg:hidden" />
                  </div>
                  <p className="text-caption text-muted">{t("home.services.issuedBy", { authority: t(keys.authority) })}</p>
                  <div className="mt-auto flex items-center justify-between gap-2 border-t border-line pt-3">
                    <span className="inline-flex items-center gap-2 text-small font-semibold text-ink">
                      <FileText aria-hidden className="size-5 text-primary" />
                      {t(documentsNeeded(service.id) === 1 ? "home.services.docsOne" : "home.services.docs", { n: documentsNeeded(service.id) })}
                    </span>
                    <span className="inline-flex items-center gap-1.5 text-small font-bold text-primary">
                      {t("home.services.start")}
                      <ArrowRight aria-hidden className="size-5 transition-transform duration-200 ease-civic group-hover:translate-x-0.5" />
                    </span>
                  </div>
                </Link>
              </li>
            );
          })}
        </ul>
      </Section>
    </>
  );
}
