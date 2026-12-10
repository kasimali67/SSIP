"use client";

import { AnimatePresence, motion } from "framer-motion";
import { ArrowRight, Check, Globe } from "lucide-react";
import { useEffect, useRef, useState, type KeyboardEvent } from "react";

import { Button } from "@/components/ui/button";
import { DemoBanner } from "@/components/shell/DemoBanner";
import { BrandMark } from "@/components/shell/Wordmark";
import {
  LANGS,
  LANGUAGE_GLYPHS,
  LANGUAGE_SAMPLES,
  NATIVE_LANGUAGE_NAMES,
  translate,
  type Lang,
} from "@/lib/i18n/dictionaries";
import { useLanguage } from "@/lib/LanguageContext";
import { fadeUp, quick, stagger } from "@/lib/motion";
import { cn } from "@/lib/utils";

/** Speech bubbles with અ / अ / A: the picker illustration from the mockup. */
function PickerArt() {
  return (
    <svg viewBox="0 0 358 132" className="h-[132px] w-full max-w-[358px]" aria-hidden>
      <rect x="40" y="26" width="104" height="72" rx="20" className="fill-primary-soft stroke-primary-line" />
      <path d="M68 98 l-8 16 l24 -16z" className="fill-primary-soft stroke-primary-line" />
      <text x="92" y="74" textAnchor="middle" fontWeight="800" fontSize="34" className="fill-primary" style={{ fontFamily: "var(--font-gujarati)" }}>
        અ
      </text>
      <rect x="132" y="10" width="96" height="66" rx="20" className="fill-primary" />
      <text x="180" y="54" textAnchor="middle" fontWeight="800" fontSize="32" fill="#fff" style={{ fontFamily: "var(--font-devanagari)" }}>
        अ
      </text>
      <rect x="216" y="38" width="100" height="70" rx="20" fill="#fff" className="stroke-line-strong" />
      <path d="M290 108 l8 16 l-22 -16z" fill="#fff" className="stroke-line-strong" />
      <text x="266" y="84" textAnchor="middle" fontWeight="800" fontSize="32" className="fill-ink" style={{ fontFamily: "var(--font-devanagari)" }}>
        A
      </text>
      <circle cx="320" cy="30" r="9" className="fill-accent" />
    </svg>
  );
}

/**
 * Full-screen picker on the first visit (nothing stored yet). The choice is
 * remembered in localStorage; the language pill changes it later.
 */
export function LanguagePicker() {
  const { ready, chosen, setLang } = useLanguage();
  const [selected, setSelected] = useState<Lang>("gu");
  const cards = useRef<Array<HTMLButtonElement | null>>([]);
  const open = ready && !chosen;

  useEffect(() => {
    if (!open) return;
    cards.current[LANGS.indexOf("gu")]?.focus();
    document.body.style.overflow = "hidden";
    return () => {
      document.body.style.overflow = "";
    };
  }, [open]);

  const onKeyDown = (event: KeyboardEvent<HTMLDivElement>) => {
    const delta = event.key === "ArrowDown" || event.key === "ArrowRight" ? 1 : event.key === "ArrowUp" || event.key === "ArrowLeft" ? -1 : 0;
    if (!delta) return;
    event.preventDefault();
    const next = LANGS[(LANGS.indexOf(selected) + delta + LANGS.length) % LANGS.length];
    setSelected(next);
    cards.current[LANGS.indexOf(next)]?.focus();
  };

  const others = LANGS.filter((code) => code !== selected);

  return (
    <AnimatePresence>
      {open ? (
        <motion.div
          key="picker"
          role="dialog"
          aria-modal="true"
          aria-labelledby="picker-title"
          lang={selected}
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          exit={{ opacity: 0 }}
          transition={quick}
          className="fixed inset-0 z-[70] flex flex-col overflow-y-auto bg-bg"
        >
          <DemoBanner lang={selected} />
          <div className="border-b border-line bg-surface">
            <div className="page flex min-h-16 items-center gap-2.5 py-2 text-[1.25rem] font-extrabold tracking-[-0.02em]" lang="en">
              <BrandMark />
              EnigmaDoc
            </div>
          </div>

          <motion.div variants={stagger} initial="hidden" animate="show" className="page flex max-w-[640px] flex-1 flex-col gap-6 pb-8 pt-6 md:pt-12">
            <motion.div variants={fadeUp}>
              <PickerArt />
            </motion.div>
            <motion.div variants={fadeUp} className="flex flex-col gap-2">
              <h1 id="picker-title" className="type-h1">
                {translate(selected, "picker.title")}
              </h1>
              <p className="type-lead">
                {others.map((code, index) => (
                  <span key={code}>
                    {index > 0 ? " · " : null}
                    <span lang={code}>{translate(code, "picker.title")}</span>
                  </span>
                ))}
              </p>
            </motion.div>

            <motion.div
              variants={fadeUp}
              role="radiogroup"
              aria-labelledby="picker-title"
              onKeyDown={onKeyDown}
              className="flex flex-col gap-4"
            >
              {LANGS.map((code, index) => {
                const checked = code === selected;
                return (
                  <button
                    key={code}
                    ref={(element) => {
                      cards.current[index] = element;
                    }}
                    type="button"
                    role="radio"
                    aria-checked={checked}
                    tabIndex={checked ? 0 : -1}
                    lang={code}
                    onClick={() => setSelected(code)}
                    onDoubleClick={() => setLang(code)}
                    className={cn(
                      "flex min-h-20 w-full items-center gap-4 rounded-card border bg-surface p-4 text-left shadow-1 transition-colors",
                      checked ? "border-2 border-primary p-[15px]" : "border-line hover:border-line-strong",
                    )}
                  >
                    <span
                      aria-hidden
                      className={cn(
                        "grid size-[52px] shrink-0 place-items-center rounded-btn text-[1.375rem] font-extrabold",
                        checked ? "bg-primary-soft text-primary" : "bg-surface-2 text-ink",
                      )}
                    >
                      {LANGUAGE_GLYPHS[code]}
                    </span>
                    <span className="flex min-w-0 flex-1 flex-col">
                      <span className="text-[1.25rem] font-bold leading-snug text-ink">{NATIVE_LANGUAGE_NAMES[code]}</span>
                      <span className="text-small text-muted">{LANGUAGE_SAMPLES[code]}</span>
                    </span>
                    <span
                      aria-hidden
                      className={cn(
                        "grid size-6 shrink-0 place-items-center rounded-full border-2",
                        checked ? "border-primary bg-primary text-white" : "border-line-strong",
                      )}
                    >
                      {checked ? <Check className="size-3.5" strokeWidth={3.5} /> : null}
                    </span>
                  </button>
                );
              })}
            </motion.div>

            <motion.p variants={fadeUp} className="flex items-center gap-2 text-small text-muted">
              <Globe aria-hidden className="size-5 shrink-0" />
              {translate(selected, "picker.note")}
            </motion.p>

            <motion.div variants={fadeUp} className="sticky bottom-0 -mx-4 mt-auto border-t border-line bg-white/[.94] px-4 pb-[max(12px,env(safe-area-inset-bottom))] pt-3 backdrop-blur-md md:static md:mx-0 md:border-0 md:bg-transparent md:p-0">
              <Button block onClick={() => setLang(selected)}>
                {translate(selected, "picker.continue")}
                <ArrowRight aria-hidden className="size-5" />
              </Button>
            </motion.div>
          </motion.div>
        </motion.div>
      ) : null}
    </AnimatePresence>
  );
}
