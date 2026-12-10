"use client";

import { Download } from "lucide-react";
import { useEffect, useSyncExternalStore } from "react";

import { useFeature, useFeatures } from "@/lib/features";
import { useLanguage } from "@/lib/LanguageContext";

/**
 * Installable app (round 2, feature `pwa`). With the flag on (production build only): adds the
 * manifest link and registers /sw.js. With the flag off: removes both and unregisters any
 * worker left from an earlier round 2 run, so round 1 never serves cached pages.
 */
interface BeforeInstallPromptEvent extends Event {
  prompt: () => Promise<void>;
  userChoice: Promise<{ outcome: "accepted" | "dismissed" }>;
}

let deferredPrompt: BeforeInstallPromptEvent | null = null;
const listeners = new Set<() => void>();
const notify = () => listeners.forEach((listener) => listener());

if (typeof window !== "undefined") {
  window.addEventListener("beforeinstallprompt", (event) => {
    event.preventDefault();
    deferredPrompt = event as BeforeInstallPromptEvent;
    notify();
  });
  window.addEventListener("appinstalled", () => {
    deferredPrompt = null;
    notify();
  });
}

function subscribe(listener: () => void) {
  listeners.add(listener);
  return () => listeners.delete(listener);
}

function setHeadLink(rel: string, href: string, on: boolean) {
  const existing = document.head.querySelector<HTMLLinkElement>(`link[rel="${rel}"][data-pwa]`);
  if (on && !existing) {
    const link = document.createElement("link");
    link.rel = rel;
    link.href = href;
    link.dataset.pwa = "true";
    document.head.appendChild(link);
  } else if (!on && existing) {
    existing.remove();
  }
}

export function PwaSetup() {
  const { features, source } = useFeatures();
  const enabled = features.pwa;

  useEffect(() => {
    if (!("serviceWorker" in navigator)) return;
    // Register only on the backend's answer: the build-time fallback preset may differ.
    if (enabled && source !== "backend") return;
    const on = enabled && process.env.NODE_ENV === "production";
    setHeadLink("manifest", "/manifest.webmanifest", on);
    setHeadLink("apple-touch-icon", "/icons/apple-touch-icon.png", on);
    if (on) {
      navigator.serviceWorker.register("/sw.js").catch(() => {
        /* not installable in this browser; the site still works */
      });
    } else {
      navigator.serviceWorker
        .getRegistrations()
        .then((registrations) =>
          registrations
            .filter((registration) => (registration.active ?? registration.waiting ?? registration.installing)?.scriptURL.endsWith("/sw.js"))
            .forEach((registration) => void registration.unregister()),
        )
        .catch(() => {});
    }
  }, [enabled, source]);

  return null;
}

/** "Install app" button; shown only when the browser offers installation and the flag is on. */
export function InstallAppButton() {
  const { t } = useLanguage();
  const enabled = useFeature("pwa");
  const available = useSyncExternalStore(subscribe, () => deferredPrompt !== null, () => false);
  if (!enabled || !available) return null;

  async function install() {
    const prompt = deferredPrompt;
    if (!prompt) return;
    await prompt.prompt();
    await prompt.userChoice.catch(() => null);
    deferredPrompt = null;
    notify();
  }

  return (
    <button
      type="button"
      onClick={() => void install()}
      className="inline-flex min-h-12 items-center gap-2 rounded-full border border-primary-line bg-primary-soft px-4 text-small font-semibold text-primary transition-colors duration-150 ease-civic hover:border-primary motion-safe:active:scale-[.98]"
    >
      <Download aria-hidden className="size-5" />
      {t("pwa.install")}
    </button>
  );
}
