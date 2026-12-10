"use client";

import { FlaskConical, ShieldCheck } from "lucide-react";
import { useRouter, useSearchParams } from "next/navigation";
import { useState } from "react";

import { ErrorState } from "@/components/common/States";
import { IconTile } from "@/components/common/IconTile";
import { BottomActionBar } from "@/components/shell/BottomActionBar";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { useFeature } from "@/lib/features";
import type { TranslationKey } from "@/lib/i18n/dictionaries";
import { useLanguage } from "@/lib/LanguageContext";
import { cn } from "@/lib/utils";

const PERSONAS = [
  { id: "match", label: "consent.persona.match" },
  { id: "spelling_variant", label: "consent.persona.spelling_variant" },
  { id: "dob_mismatch", label: "consent.persona.dob_mismatch" },
] as const satisfies readonly { id: string; label: TranslationKey }[];

const SHARED_FIELDS: TranslationKey[] = ["fields.name", "fields.dob", "fields.gender", "fields.idLast4"];

/**
 * Simulated consent screen for DIGILOCKER_MODE=sandbox. Labelled as simulated and
 * styled as this app (no DigiLocker branding), so it can never be mistaken for the
 * real government service. Shown when the demo_mode feature is on.
 */
export function SandboxConsent() {
  const { t } = useLanguage();
  const router = useRouter();
  const params = useSearchParams();
  const demoMode = useFeature("demo_mode") || process.env.NEXT_PUBLIC_DEMO_MODE === "true";
  const [persona, setPersona] = useState<(typeof PERSONAS)[number]["id"]>("match");
  const state = params.get("state") ?? "";

  if (!demoMode) return <ErrorState title={t("consent.title")} body={t("consent.unavailable")} />;
  if (!/^[A-Za-z0-9_-]{20,128}$/.test(state)) return <ErrorState title={t("consent.title")} body={t("consent.invalid")} />;

  const go = (query: Record<string, string>) => router.push(`/verify?${new URLSearchParams({ ...query, state })}`);

  return (
    <Card className="flex flex-col gap-5 p-4 md:p-6">
      <div className="flex flex-wrap items-center gap-3">
        <IconTile icon={ShieldCheck} />
        <h2 className="type-h3 mr-auto text-ink">{t("consent.title")}</h2>
        <span className="inline-flex items-center gap-1.5 rounded-full border border-accent-line bg-accent-soft px-3 py-1 text-caption font-bold text-accent-ink">
          <FlaskConical aria-hidden className="size-4" />
          {t("consent.simulated")}
        </span>
      </div>

      <div className="flex flex-col gap-2">
        <p className="text-body text-ink">{t("consent.body")}</p>
        <ul className="flex flex-wrap gap-2">
          {SHARED_FIELDS.map((key) => (
            <li key={key} className="rounded-full bg-surface-2 px-3 py-1 text-caption font-semibold text-ink">
              {t(key)}
            </li>
          ))}
        </ul>
      </div>

      <fieldset className="flex flex-col gap-2">
        <legend className="mb-2 text-small font-semibold text-ink">{t("consent.persona")}</legend>
        {PERSONAS.map((item) => (
          <label
            key={item.id}
            className={cn(
              "flex min-h-14 cursor-pointer items-center gap-3 rounded-btn border px-4 transition-colors",
              persona === item.id ? "border-2 border-primary bg-primary-soft px-[15px]" : "border-line-strong bg-surface hover:bg-surface-2",
            )}
          >
            <input
              type="radio"
              name="persona"
              value={item.id}
              checked={persona === item.id}
              onChange={() => setPersona(item.id)}
              className="size-5 accent-[var(--primary)]"
            />
            <span className="text-body font-semibold text-ink">{t(item.label)}</span>
          </label>
        ))}
      </fieldset>

      <BottomActionBar>
        <Button variant="secondary" onClick={() => go({ error: "access_denied" })} className="flex-1 md:flex-none">
          {t("consent.deny")}
        </Button>
        <Button onClick={() => go({ code: `sandbox:${persona}` })} className="flex-1 md:flex-none">
          {t("consent.allow")}
        </Button>
      </BottomActionBar>
    </Card>
  );
}
