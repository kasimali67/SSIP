"use client";

import { useEffect, useRef, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import { motion, AnimatePresence } from "framer-motion";

import { Stepper } from "@/components/journey/Stepper";
import { getApplication, saveApplication } from "@/lib/applicationStore";

// ─── Hydration guard ──────────────────────────────────────────────────────
function useMounted() {
  const [m, setM] = useState(false);
  useEffect(() => setM(true), []);
  return m;
}

// ─── Typing-effect steps ──────────────────────────────────────────────────
const TYPING_STEPS = [
  "Dispatching secure automation worker…",
  "Connecting to government sandbox…",
  "Verifying citizen credentials…",
  "Auto-filling demographic form…",
  "Submitting via Playwright worker…",
  "Complete ✓",
];

function generateRefId(): string {
  const suffix = Math.random().toString(16).slice(2, 6).toUpperCase();
  return `DEMO-2026-${suffix}`;
}

export default function ProcessingPage() {
  const params  = useParams<{ serviceId: string }>();
  const router  = useRouter();
  const mounted = useMounted();

  const [stepIdx, setStepIdx] = useState(0);
  const [progress, setProgress] = useState(0);

  // Advance typing steps
  useEffect(() => {
    const interval = setInterval(() => {
      setStepIdx((i) => Math.min(i + 1, TYPING_STEPS.length - 1));
      setProgress((p) => Math.min(p + 100 / TYPING_STEPS.length, 100));
    }, 500);
    return () => clearInterval(interval);
  }, []);

  // Navigate to receipt after 3 s
  useEffect(() => {
    const timer = window.setTimeout(() => {
      const application = getApplication();
      saveApplication({
        ...application,
        serviceId: params.serviceId,
        refId: generateRefId(),
        step: 5,
        workerStatus: "complete",
      });
      router.push(`/services/${params.serviceId}/receipt`);
    }, 3000);
    return () => window.clearTimeout(timer);
  }, [params.serviceId, router]);

  return (
    <main className="min-h-screen bg-[#f8fafc] px-4 py-8">
      <div className="mx-auto max-w-md">
        <Stepper current={4} />

        <div className="mt-8 overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-[0_8px_30px_rgb(0,0,0,0.06)]">
          {/* Circular SVG spinner */}
          <div className="flex flex-col items-center px-8 pt-10 pb-6">
            {mounted ? (
              <div className="relative h-24 w-24">
                {/* Track */}
                <svg className="absolute inset-0 h-full w-full -rotate-90" viewBox="0 0 96 96">
                  <circle cx="48" cy="48" r="40" fill="none" stroke="#e2e8f0" strokeWidth="6" />
                  <motion.circle
                    cx="48" cy="48" r="40"
                    fill="none"
                    stroke="url(#spinner-grad)"
                    strokeWidth="6"
                    strokeLinecap="round"
                    strokeDasharray={`${2 * Math.PI * 40}`}
                    strokeDashoffset={`${2 * Math.PI * 40 * (1 - progress / 100)}`}
                    transition={{ duration: 0.5, ease: "easeOut" }}
                  />
                  <defs>
                    <linearGradient id="spinner-grad" x1="0%" y1="0%" x2="100%" y2="0%">
                      <stop offset="0%"   stopColor="#2563eb" />
                      <stop offset="100%" stopColor="#818cf8" />
                    </linearGradient>
                  </defs>
                </svg>
                {/* Percentage */}
                <div className="absolute inset-0 flex items-center justify-center">
                  <motion.span
                    key={Math.round(progress)}
                    initial={{ opacity: 0, scale: 0.8 }}
                    animate={{ opacity: 1, scale: 1 }}
                    className="text-lg font-black text-slate-800"
                  >
                    {Math.round(progress)}%
                  </motion.span>
                </div>
              </div>
            ) : (
              <div className="h-24 w-24 rounded-full border-[6px] border-slate-100" />
            )}

            {/* Typing steps */}
            <div className="mt-6 min-h-[2.5rem] text-center">
              <AnimatePresence mode="wait">
                <motion.p
                  key={stepIdx}
                  initial={{ opacity: 0, y: 8 }}
                  animate={{ opacity: 1, y: 0 }}
                  exit={{ opacity: 0, y: -8 }}
                  transition={{ duration: 0.3 }}
                  className={`text-sm font-semibold ${
                    stepIdx === TYPING_STEPS.length - 1 ? "text-emerald-600" : "text-slate-700"
                  }`}
                >
                  {TYPING_STEPS[stepIdx]}
                </motion.p>
              </AnimatePresence>
            </div>

            {/* Skeleton loading rows */}
            <div className="mt-6 w-full space-y-2.5">
              {[80, 60, 70].map((w, i) => (
                <div
                  key={i}
                  className="h-3 rounded-full bg-slate-100 animate-pulse"
                  style={{ width: `${w}%` }}
                />
              ))}
            </div>
          </div>

          {/* Dot indicators */}
          <div className="flex justify-center gap-1.5 pb-8">
            {TYPING_STEPS.map((_, i) => (
              <motion.span
                key={i}
                animate={{
                  backgroundColor: i <= stepIdx ? "#2563eb" : "#e2e8f0",
                  scale: i === stepIdx ? 1.3 : 1,
                }}
                transition={{ duration: 0.25 }}
                className="h-1.5 w-1.5 rounded-full"
                style={{ backgroundColor: "#e2e8f0" }}
              />
            ))}
          </div>
        </div>

        <p className="mt-4 text-center text-xs text-slate-400">
          Please do not close this window. This usually takes a few seconds.
        </p>
      </div>
    </main>
  );
}
