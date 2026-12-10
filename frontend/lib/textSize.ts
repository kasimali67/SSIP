"use client";

/**
 * Text size toggle A / A+ / A++ → root font-size 100% / 112.5% / 125%
 * (html[data-size] in globals.css). Remembered in localStorage; an inline
 * script in app/layout.tsx applies it before first paint.
 */
import { useCallback, useSyncExternalStore } from "react";

export type TextSize = 0 | 1 | 2;
export const TEXT_SIZES: readonly TextSize[] = [0, 1, 2];
export const TEXT_SIZE_LABELS: Record<TextSize, string> = { 0: "A", 1: "A+", 2: "A++" };
export const TEXT_SIZE_STORAGE_KEY = "text-size";

const listeners = new Set<() => void>();

function read(): TextSize {
  try {
    const raw = Number(window.localStorage.getItem(TEXT_SIZE_STORAGE_KEY));
    if (raw === 1 || raw === 2) return raw;
  } catch {
    /* default size */
  }
  return 0;
}

function apply(size: TextSize): void {
  if (size === 0) document.documentElement.removeAttribute("data-size");
  else document.documentElement.setAttribute("data-size", String(size));
}

function subscribe(listener: () => void): () => void {
  listeners.add(listener);
  return () => listeners.delete(listener);
}

export function useTextSize(): { size: TextSize; setSize: (size: TextSize) => void; cycle: () => void } {
  const size = useSyncExternalStore(subscribe, read, () => 0 as TextSize);
  const setSize = useCallback((next: TextSize) => {
    try {
      window.localStorage.setItem(TEXT_SIZE_STORAGE_KEY, String(next));
    } catch {
      /* applies for this visit only */
    }
    apply(next);
    listeners.forEach((listener) => listener());
  }, []);
  const cycle = useCallback(() => setSize(((read() + 1) % 3) as TextSize), [setSize]);
  return { size, setSize, cycle };
}
