"use client";

import { Loader2, LogIn } from "lucide-react";
import { useRouter } from "next/navigation";
import { useState, type FormEvent } from "react";

import { FeatureGate } from "@/components/common/FeatureGate";
import { PageHeader } from "@/components/common/PageHeader";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import type { TranslationKey } from "@/lib/i18n/dictionaries";
import { useLanguage } from "@/lib/LanguageContext";
import { getSupabaseClient } from "@/lib/supabaseClient";

/** Supabase sign-in (round 2, feature supabase_login). Round 1 shows "coming soon". */
export default function LoginPage() {
  const router = useRouter();
  const { t, tEn } = useLanguage();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<TranslationKey | null>(null);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setLoading(true);
    setError(null);
    const client = getSupabaseClient();
    if (!client) {
      setLoading(false);
      setError("login.notConfigured");
      return;
    }
    const { error: signInError } = await client.auth.signInWithPassword({ email, password });
    setLoading(false);
    if (signInError) {
      setError("login.failed");
      return;
    }
    router.push("/upload");
  }

  return (
    <FeatureGate feature="supabase_login">
      <div className="page max-w-[560px]">
        <PageHeader title={t("login.title")} english={tEn("login.title")} lead={t("login.lead")} />
        <Card className="p-4 md:p-6">
          <form onSubmit={handleSubmit} className="flex flex-col gap-5">
            <div className="flex flex-col gap-2">
              <Label htmlFor="email">{t("login.email")}</Label>
              <Input id="email" type="email" autoComplete="email" required value={email} onChange={(e) => setEmail(e.target.value)} />
            </div>
            <div className="flex flex-col gap-2">
              <Label htmlFor="password">{t("login.password")}</Label>
              <Input
                id="password"
                type="password"
                autoComplete="current-password"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
              />
            </div>
            {error ? (
              <p role="alert" className="rounded-btn bg-danger-soft px-4 py-3 text-small font-medium text-danger">
                {t(error)}
              </p>
            ) : null}
            <Button type="submit" block disabled={loading}>
              {loading ? <Loader2 aria-hidden className="animate-spin" /> : <LogIn aria-hidden />}
              {t("login.submit")}
            </Button>
          </form>
        </Card>
      </div>
    </FeatureGate>
  );
}
