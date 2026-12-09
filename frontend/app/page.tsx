"use client";

import { useEffect, useRef, useState } from "react";
import Link from "next/link";
import {
  CheckCircle2,
  Clock,
  CreditCard,
  FileSearch,
  Fingerprint,
  Lock,
  Search,
  ScanLine,
  ShoppingBasket,
  Sparkles,
  Vote,
  type LucideIcon,
} from "lucide-react";
import { motion, useInView } from "framer-motion";

import { SERVICES } from "@/lib/services";

// ─── Hydration-safe mount guard ───────────────────────────────────────────
function useMounted() {
  const [mounted, setMounted] = useState(false);
  useEffect(() => setMounted(true), []);
  return mounted;
}

// ─── Service card config ─────────────────────────────────────────────────
const SERVICE_META: Record<
  string,
  { icon: LucideIcon; accentClass: string; glowClass: string; iconColor: string }
> = {
  "pan-apply":      { icon: CreditCard,   accentClass: "border-blue-500/30",   glowClass: "ed-service-pan",    iconColor: "text-blue-600" },
  "aadhaar-update": { icon: Fingerprint,  accentClass: "border-emerald-500/30", glowClass: "ed-service-aadhaar", iconColor: "text-emerald-600" },
  "ration-card":    { icon: ShoppingBasket, accentClass: "border-amber-500/30", glowClass: "ed-service-ration",  iconColor: "text-amber-600" },
  "voter-id":       { icon: Vote,         accentClass: "border-violet-500/30", glowClass: "ed-service-voter",  iconColor: "text-violet-600" },
};

const BENTO_STEPS = [
  {
    step: "01",
    title: "Select Service",
    desc: "Choose from PAN, Aadhaar, Ration Card, or Voter ID — each guided by an AI assistant.",
    icon: ScanLine,
    accent: "from-blue-50 to-indigo-50",
    iconBg: "bg-blue-600",
    span: "lg:col-span-1",
  },
  {
    step: "02",
    title: "AI Document Check",
    desc: "Drop your document. Gemini Vision extracts fields with confidence scores and lets you correct them.",
    icon: FileSearch,
    accent: "from-emerald-50 to-teal-50",
    iconBg: "bg-emerald-600",
    span: "lg:col-span-1",
  },
  {
    step: "03",
    title: "Demo Payment",
    desc: "Stripe-style checkout (₹50 test mode). UPI, Card, or Net Banking — all simulated, no real charge.",
    icon: CreditCard,
    accent: "from-violet-50 to-purple-50",
    iconBg: "bg-violet-600",
    span: "lg:col-span-1",
  },
  {
    step: "04",
    title: "Auto-Submission",
    desc: "Playwright worker auto-fills the government sandbox portal and returns a reference URN instantly.",
    icon: Sparkles,
    accent: "from-amber-50 to-orange-50",
    iconBg: "bg-amber-600",
    span: "lg:col-span-1",
  },
];

const TECH = [
  { title: "In-Memory OCR", desc: "Documents are preprocessed and read without ever touching disk.", icon: ScanLine },
  { title: "RAG Verification", desc: "Answers are grounded in indexed, official-source checklists.", icon: FileSearch },
  { title: "Secure Sandboxing", desc: "Every submission stays inside a clearly labelled demo environment.", icon: Lock },
];

// ─── Status Tracker ───────────────────────────────────────────────────────
const STATUS_STEPS = [
  { label: "Submitted",  desc: "Application received by portal",    icon: CheckCircle2, color: "text-emerald-600", bg: "bg-emerald-50 border-emerald-200" },
  { label: "Processing", desc: "Automated worker running checks",   icon: Clock,        color: "text-blue-600",   bg: "bg-blue-50 border-blue-200" },
  { label: "Approved",   desc: "Reference URN issued to applicant", icon: Sparkles,     color: "text-violet-600", bg: "bg-violet-50 border-violet-200" },
];

const REF_REGEX = /^DEMO-2026-[0-9A-F]{4}$/i;

function StatusTracker() {
  const [query, setQuery]     = useState("");
  const [result, setResult]   = useState<null | "found" | "not_found">(null);
  const [loading, setLoading] = useState(false);

  const lookup = () => {
    const trimmed = query.trim().toUpperCase();
    setLoading(true);
    setTimeout(() => {
      setResult(REF_REGEX.test(trimmed) ? "found" : "not_found");
      setLoading(false);
    }, 800);
  };

  return (
    <section className="mx-auto max-w-2xl px-5 pb-20">
      <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-[0_4px_16px_rgb(0,0,0,0.05)]">
        <div className="mb-5 flex items-center gap-3">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-blue-600 text-white">
            <Search className="h-4 w-4" />
          </div>
          <div>
            <h2 className="font-bold text-slate-900">Track your application</h2>
            <p className="text-xs text-slate-500">Enter your reference ID (e.g. DEMO-2026-A3F1)</p>
          </div>
        </div>

        <div className="flex gap-2">
          <input
            type="text"
            value={query}
            onChange={(e) => { setQuery(e.target.value); setResult(null); }}
            onKeyDown={(e) => { if (e.key === "Enter") lookup(); }}
            placeholder="DEMO-2026-XXXX"
            className="h-11 flex-1 rounded-xl border border-slate-200 bg-slate-50 px-4 text-sm font-mono text-slate-800 placeholder:text-slate-400 focus:border-blue-500 focus:outline-none focus:ring-2 focus:ring-blue-500/20"
          />
          <button
            type="button"
            onClick={lookup}
            disabled={loading || query.trim().length === 0}
            className="rounded-xl bg-blue-600 px-5 text-sm font-semibold text-white shadow-sm hover:bg-blue-700 transition-colors disabled:opacity-50"
          >
            {loading ? "…" : "Track"}
          </button>
        </div>

        {result === "not_found" && (
          <p className="mt-3 text-xs text-red-500">No application found for that ID. Check the format: DEMO-2026-XXXX</p>
        )}

        {result === "found" && (
          <div className="mt-5 space-y-3">
            {STATUS_STEPS.map((s, i) => {
              const Icon = s.icon;
              return (
                <div key={s.label} className={`flex items-start gap-3 rounded-xl border px-4 py-3 ${s.bg}`}>
                  <Icon className={`mt-0.5 h-4 w-4 shrink-0 ${s.color}`} />
                  <div className="flex-1">
                    <p className={`text-sm font-semibold ${s.color}`}>{s.label}</p>
                    <p className="text-xs text-slate-500">{s.desc}</p>
                  </div>
                  {i < STATUS_STEPS.length - 1 ? (
                    <span className="rounded-full bg-white border border-slate-200 px-2 py-0.5 text-[10px] font-semibold text-slate-500">Done</span>
                  ) : (
                    <span className="rounded-full bg-violet-600 px-2 py-0.5 text-[10px] font-bold text-white">Complete</span>
                  )}
                </div>
              );
            })}
          </div>
        )}
      </div>
    </section>
  );
}

// ─── Animation variants ───────────────────────────────────────────────────
const fadeUp = {
  hidden: { opacity: 0, y: 24 },
  show:   { opacity: 1, y: 0, transition: { duration: 0.5, ease: "easeOut" as const } },
};

const stagger = { show: { transition: { staggerChildren: 0.1 } } };

// ─── Section wrapper with scroll-triggered fade ───────────────────────────
function FadeSection({ children, className = "" }: { children: React.ReactNode; className?: string }) {
  const ref = useRef<HTMLDivElement>(null);
  const inView = useInView(ref, { once: true, margin: "-60px" });
  return (
    <motion.div
      ref={ref}
      initial="hidden"
      animate={inView ? "show" : "hidden"}
      variants={stagger}
      className={className}
    >
      {children}
    </motion.div>
  );
}

export default function Home() {
  const mounted = useMounted();

  return (
    <div className="min-h-screen bg-white text-slate-900">

      {/* ── Floating nav ──────────────────────────────────────────────────── */}
      <header className="sticky top-0 z-50 ed-nav-glass">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-5 py-3.5">
          <div className="flex items-center gap-2.5">
            <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-blue-600 text-white font-black text-sm">E</span>
            <span className="text-base font-bold tracking-tight text-slate-900">
              EnigmaDoc <span className="text-blue-600">AI</span>
            </span>
          </div>
          <div className="flex items-center gap-3">
            <span className="ed-badge-demo">SSIP STAGE 2 PROTOTYPE</span>
            <Link
              href="/login"
              className="rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-sm font-medium text-slate-700 shadow-sm hover:bg-slate-50 transition-colors"
            >
              Sign in
            </Link>
          </div>
        </div>
      </header>

      <main>

        {/* ── Hero ─────────────────────────────────────────────────────────── */}
        <section className="relative overflow-hidden px-5 pb-20 pt-20 text-center">
          {/* Radial glow background */}
          <div
            aria-hidden
            className="pointer-events-none absolute inset-0 flex items-start justify-center"
          >
            <div className="h-[480px] w-[900px] rounded-full bg-blue-50 opacity-60 blur-3xl -translate-y-24" />
          </div>

          {mounted ? (
            <motion.div
              initial="hidden"
              animate="show"
              variants={stagger}
              className="relative"
            >
              <motion.div variants={fadeUp}>
                <span className="inline-flex items-center gap-1.5 rounded-full border border-blue-200 bg-blue-50 px-3 py-1 text-xs font-semibold text-blue-700 mb-5">
                  <Sparkles className="h-3 w-3" />
                  SSIP Stage 2 Prototype — Gujarat Innovation
                </span>
              </motion.div>

              <motion.h1
                variants={fadeUp}
                className="mx-auto max-w-3xl text-5xl font-black tracking-tight leading-[1.12]"
              >
                Digital citizen services,{" "}
                <span className="bg-gradient-to-r from-blue-600 via-blue-500 to-indigo-500 bg-clip-text text-transparent">
                  simplified by AI
                </span>
              </motion.h1>

              <motion.p
                variants={fadeUp}
                className="mx-auto mt-5 max-w-xl text-lg text-slate-500 leading-relaxed"
              >
                Document ingestion, OCR verification, and assisted application for
                common government services — in one guided, conversational journey.
              </motion.p>

              <motion.div
                variants={fadeUp}
                className="mt-8 flex flex-wrap items-center justify-center gap-3"
              >
                <Link
                  href="#services"
                  className="rounded-xl bg-blue-600 px-6 py-3 text-sm font-semibold text-white shadow-md hover:bg-blue-700 transition-colors"
                >
                  Get started free
                </Link>
                <a
                  href="https://github.com"
                  className="rounded-xl border border-slate-200 bg-white px-6 py-3 text-sm font-semibold text-slate-700 shadow-sm hover:bg-slate-50 transition-colors"
                >
                  View source →
                </a>
              </motion.div>

              {/* Trust micro-badges */}
              <motion.div
                variants={fadeUp}
                className="mt-8 flex flex-wrap items-center justify-center gap-5 text-xs text-slate-400"
              >
                {["Gemini Vision OCR", "DigiLocker Sandbox", "Playwright Automation", "SSIP 2026"].map((t) => (
                  <span key={t} className="flex items-center gap-1.5">
                    <span className="h-1.5 w-1.5 rounded-full bg-emerald-400" />
                    {t}
                  </span>
                ))}
              </motion.div>
            </motion.div>
          ) : null}
        </section>

        {/* ── Service grid ─────────────────────────────────────────────────── */}
        <section id="services" className="mx-auto max-w-6xl px-5 pb-16">
          <FadeSection>
            <motion.div variants={fadeUp} className="mb-8 flex items-end justify-between">
              <div>
                <h2 className="text-2xl font-bold tracking-tight">Choose a service</h2>
                <p className="mt-1 text-sm text-slate-500">
                  Each service is guided by an AI assistant and takes under 5 minutes.
                </p>
              </div>
              <span className="hidden sm:block text-xs text-slate-400">{SERVICES.length} services available</span>
            </motion.div>

            <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
              {SERVICES.map((service) => {
                const meta = SERVICE_META[service.id] ?? { icon: CreditCard, accentClass: "", glowClass: "", iconColor: "text-blue-600" };
                const Icon = meta.icon;
                return (
                  <motion.div
                    key={service.id}
                    variants={fadeUp}
                    className={`ed-service-card ${meta.glowClass} flex flex-col rounded-2xl border bg-white p-5 ${meta.accentClass}`}
                  >
                    <div className="flex items-start justify-between">
                      <div className={`flex h-10 w-10 items-center justify-center rounded-xl bg-slate-50 ${meta.iconColor}`}>
                        <Icon className="h-5 w-5" />
                      </div>
                      <span className="rounded-full bg-slate-50 px-2 py-0.5 text-[10px] font-semibold text-slate-500">
                        ₹{service.demoFee}
                      </span>
                    </div>
                    <h3 className="mt-4 font-bold text-slate-900">{service.name}</h3>
                    <p className="mt-1 flex-1 text-xs text-slate-500 leading-relaxed">
                      {service.summary}
                    </p>
                    <p className="mt-1.5 text-[10px] font-medium text-slate-400 uppercase tracking-wide">
                      {service.department}
                    </p>
                    <Link
                      href={`/services/${service.id}`}
                      className="mt-4 block rounded-xl bg-slate-900 px-4 py-2.5 text-center text-xs font-bold text-white hover:bg-slate-700 transition-colors"
                    >
                      Start application →
                    </Link>
                  </motion.div>
                );
              })}
            </div>
          </FadeSection>
        </section>

        {/* ── Bento "How It Works" ─────────────────────────────────────────── */}
        <section className="mx-auto max-w-6xl px-5 pb-20">
          <FadeSection>
            <motion.div variants={fadeUp} className="mb-8 text-center">
              <h2 className="text-2xl font-bold tracking-tight">How it works</h2>
              <p className="mt-1 text-sm text-slate-500">Four steps. Minutes, not days.</p>
            </motion.div>

            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
              {BENTO_STEPS.map((item) => {
                const Icon = item.icon;
                return (
                  <motion.div
                    key={item.step}
                    variants={fadeUp}
                    className={`ed-bento bg-gradient-to-br ${item.accent}`}
                  >
                    <div className={`flex h-9 w-9 items-center justify-center rounded-xl ${item.iconBg} text-white shadow-sm`}>
                      <Icon className="h-4 w-4" />
                    </div>
                    <p className="mt-4 text-[10px] font-bold uppercase tracking-widest text-slate-400">
                      Step {item.step}
                    </p>
                    <h3 className="mt-1 font-bold text-slate-900">{item.title}</h3>
                    <p className="mt-1.5 text-xs leading-relaxed text-slate-500">{item.desc}</p>
                  </motion.div>
                );
              })}
            </div>
          </FadeSection>
        </section>

        {/* ── Status Tracker ───────────────────────────────────────────────── */}
        <div className="mb-4 text-center">
          <span className="text-xs font-semibold uppercase tracking-widest text-slate-400">
            Already applied?
          </span>
        </div>
        <StatusTracker />

        {/* ── Technology section ───────────────────────────────────────────── */}
        <section className="border-t border-slate-100 bg-slate-50 px-5 py-16">
          <FadeSection className="mx-auto max-w-6xl">
            <motion.div variants={fadeUp} className="mb-8 text-center">
              <h2 className="text-2xl font-bold tracking-tight">Built on modern infrastructure</h2>
            </motion.div>
            <div className="grid gap-5 md:grid-cols-3">
              {TECH.map((item) => {
                const Icon = item.icon;
                return (
                  <motion.div key={item.title} variants={fadeUp} className="ed-card p-6">
                    <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-blue-50 text-blue-600">
                      <Icon className="h-5 w-5" />
                    </div>
                    <h3 className="mt-4 font-bold text-slate-900">{item.title}</h3>
                    <p className="mt-1.5 text-sm text-slate-500 leading-relaxed">{item.desc}</p>
                  </motion.div>
                );
              })}
            </div>
          </FadeSection>
        </section>

      </main>

      {/* ── Footer ───────────────────────────────────────────────────────── */}
      <footer className="border-t border-slate-100 bg-white px-5 py-10">
        <div className="mx-auto flex max-w-6xl flex-col items-center gap-3 text-center">
          <div className="flex items-center gap-2">
            <span className="flex h-7 w-7 items-center justify-center rounded-lg bg-blue-600 text-white font-black text-xs">E</span>
            <span className="font-bold text-slate-900">EnigmaDoc AI</span>
          </div>
          <p className="max-w-sm text-xs text-slate-400 leading-relaxed">
            Demo sandbox for citizen service automation. Not affiliated with any government body.
            All data is ephemeral and never persisted.
          </p>
          <div className="flex gap-4 text-xs text-slate-400">
            <span>SSIP Stage 2 — Gujarat</span>
            <span>·</span>
            <span>© 2026 EnigmaDoc AI</span>
            <span>·</span>
            <span className="text-emerald-600 font-medium">Sandbox Mode</span>
          </div>
        </div>
      </footer>
    </div>
  );
}
