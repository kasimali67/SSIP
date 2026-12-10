"use client";

import { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { Camera, FileSearch, Loader2, ShieldCheck } from "lucide-react";

import { IconTile } from "@/components/common/IconTile";
import { EmptyState, ErrorState, SkeletonCard } from "@/components/common/States";
import { BottomActionBar } from "@/components/shell/BottomActionBar";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { VerificationResult } from "@/components/verification/VerificationResult";
import { useLanguage } from "@/lib/LanguageContext";
import type { TranslationKey } from "@/lib/i18n/dictionaries";
import { completeDigiLocker, startDigiLocker, type CrossVerificationResult } from "@/lib/api/verification";
import { clearPendingFields, loadPendingFields, type PendingFields } from "@/lib/verificationStore";

type Phase =
  | { kind: "idle"; fields: PendingFields | null }
  | { kind: "redirecting" }
  | { kind: "verifying"; code: string; state: string; fields: PendingFields }
  | { kind: "done"; result: CrossVerificationResult }
  | { kind: "error"; message: TranslationKey; canRetry: boolean };

function initialPhase(params: URLSearchParams): Phase {
  const fields = loadPendingFields();
  if (params.get("error")) return { kind: "error", message: "verify.denied", canRetry: Boolean(fields) };
  const code = params.get("code");
  const state = params.get("state");
  if (code && state) {
    return fields
      ? { kind: "verifying", code, state, fields }
      : { kind: "error", message: "verify.noDocument", canRetry: false };
  }
  return { kind: "idle", fields };
}

export function VerifyFlow() {
  const { t } = useLanguage();
  const params = useSearchParams();
  const [phase, setPhase] = useState<Phase>(() => initialPhase(new URLSearchParams(params.toString())));
  const started = useRef(false); // the state token is single-use: never submit it twice

  useEffect(() => {
    if (phase.kind !== "verifying" || started.current) return;
    started.current = true;
    completeDigiLocker({ code: phase.code, state: phase.state, fields: phase.fields })
      .then((result) => {
        clearPendingFields();
        window.history.replaceState(null, "", "/verify");
        setPhase({ kind: "done", result });
      })
      .catch(() => setPhase({ kind: "error", message: "verify.failed", canRetry: true }));
  }, [phase]);

  const begin = async () => {
    setPhase({ kind: "redirecting" });
    try {
      const { authorization_url } = await startDigiLocker();
      window.location.assign(authorization_url);
    } catch {
      setPhase({ kind: "error", message: "verify.failed", canRetry: true });
    }
  };

  return (
    <div className="flex flex-col gap-6">
      {phase.kind === "idle" &&
        (phase.fields ? (
          <Card className="flex flex-col gap-4 p-4 md:p-6">
            <div className="flex items-start gap-3">
              <IconTile icon={ShieldCheck} />
              <p className="text-body text-ink">{t("verify.intro")}</p>
            </div>
            <BottomActionBar>
              <Button onClick={begin} className="flex-1 md:flex-none">
                <ShieldCheck aria-hidden />
                {t("actions.verifyDigilocker")}
              </Button>
            </BottomActionBar>
          </Card>
        ) : (
          <NoDocument />
        ))}

      {(phase.kind === "redirecting" || phase.kind === "verifying") && (
        <div className="flex flex-col gap-3">
          <p role="status" className="flex items-center gap-3 text-body font-semibold text-ink">
            <Loader2 aria-hidden className="size-6 animate-spin text-primary" />
            {t(phase.kind === "redirecting" ? "verify.redirecting" : "verify.working")}
          </p>
          <SkeletonCard lines={3} />
        </div>
      )}

      {phase.kind === "done" && <VerificationResult result={phase.result} />}

      {phase.kind === "error" &&
        (phase.canRetry ? (
          <ErrorState body={t(phase.message)} onRetry={begin} />
        ) : (
          <NoDocument message={phase.message} />
        ))}
    </div>
  );
}

function NoDocument({ message = "verify.noDocument" }: { message?: TranslationKey }) {
  const { t } = useLanguage();
  return (
    <EmptyState
      icon={FileSearch}
      title={t("state.emptyTitle")}
      body={t(message)}
      action={
        <Button asChild>
          <Link href="/upload">
            <Camera aria-hidden />
            {t("actions.uploadDocument")}
          </Link>
        </Button>
      }
    />
  );
}
