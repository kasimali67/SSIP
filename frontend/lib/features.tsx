"use client";

/**
 * Feature flags. The backend (GET /api/config, from APP_PROFILE / FEATURE_PRESET /
 * FEATURE_* in backend/.env) is the source of truth. Until it answers, or if it
 * cannot be reached, NEXT_PUBLIC_FEATURE_PRESET decides. Hidden features
 * disappear from navigation and their routes show <ComingSoon>.
 */
import { createContext, useContext, useEffect, useState, type ReactNode } from "react";

import { getPublicConfig, type AppProfile, type FeaturePreset } from "@/lib/api";

export const ROUND1_FEATURES = ["camera_upload", "chat", "read_aloud", "checklist", "demo_mode"] as const;
export const ROUND2_FEATURES = [
  "eligibility",
  "feedback",
  "pdf_prefill",
  "tracker",
  "pwa",
  "streaming",
  "sarvam_voice",
  "impact",
  "supabase_login",
] as const;

export type FeatureName = (typeof ROUND1_FEATURES)[number] | (typeof ROUND2_FEATURES)[number];
export type FeatureMap = Record<FeatureName, boolean>;

const ALL: readonly FeatureName[] = [...ROUND1_FEATURES, ...ROUND2_FEATURES];

export function featuresForPreset(preset: FeaturePreset): FeatureMap {
  const on = new Set<FeatureName>(ROUND1_FEATURES);
  if (preset === "round2") ROUND2_FEATURES.forEach((name) => on.add(name));
  return Object.fromEntries(ALL.map((name) => [name, on.has(name)])) as FeatureMap;
}

function envPreset(): FeaturePreset {
  return process.env.NEXT_PUBLIC_FEATURE_PRESET === "round2" ? "round2" : "round1";
}

function envProfile(): AppProfile {
  return process.env.NEXT_PUBLIC_APP_PROFILE === "full" ? "full" : "demo";
}

type FeatureState = {
  profile: AppProfile;
  preset: FeaturePreset;
  features: FeatureMap;
  /** "backend" once GET /api/config answered, otherwise "fallback". */
  source: "backend" | "fallback";
};

const FeatureContext = createContext<FeatureState | null>(null);

export function FeatureProvider({ children }: { children: ReactNode }) {
  const [state, setState] = useState<FeatureState>(() => ({
    profile: envProfile(),
    preset: envPreset(),
    features: featuresForPreset(envPreset()),
    source: "fallback",
  }));

  useEffect(() => {
    const controller = new AbortController();
    getPublicConfig(controller.signal)
      .then((config) => {
        const base = featuresForPreset(config.preset);
        const features = Object.fromEntries(
          ALL.map((name) => [name, typeof config.features[name] === "boolean" ? config.features[name] : base[name]]),
        ) as FeatureMap;
        setState({ profile: config.profile, preset: config.preset, features, source: "backend" });
      })
      .catch(() => {
        /* backend unreachable: keep the NEXT_PUBLIC_FEATURE_PRESET fallback */
      });
    return () => controller.abort();
  }, []);

  return <FeatureContext.Provider value={state}>{children}</FeatureContext.Provider>;
}

export function useFeatures(): FeatureState {
  const context = useContext(FeatureContext);
  if (!context) throw new Error("useFeatures must be used inside <FeatureProvider>");
  return context;
}

export function useFeature(name: FeatureName): boolean {
  return useFeatures().features[name];
}
