"use client";

import { MotionConfig } from "framer-motion";
import type { ReactNode } from "react";

import { FeatureProvider } from "@/lib/features";
import { LanguageProvider } from "@/lib/LanguageContext";

export function Providers({ children }: { children: ReactNode }) {
  return (
    <LanguageProvider>
      <FeatureProvider>
        <MotionConfig reducedMotion="user">{children}</MotionConfig>
      </FeatureProvider>
    </LanguageProvider>
  );
}
