"use client";

import { useEffect, useRef, type ReactNode } from "react";

import { cn } from "@/lib/utils";

/**
 * Main action of a screen. Phones: fixed to the bottom, white at 94% with blur and a
 * top hairline; its measured height becomes --bottom-bar-h, which pads <body>, so the
 * bar never covers content (also when text grows at A+ / A++). Tablet and desktop:
 * an ordinary inline row.
 */
export function BottomActionBar({ children, className }: { children: ReactNode; className?: string }) {
  const ref = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const element = ref.current;
    if (!element) return;
    const root = document.documentElement;
    const media = window.matchMedia("(max-width: 767px)");
    const update = () => {
      root.style.setProperty("--bottom-bar-h", media.matches ? `${element.offsetHeight}px` : "0px");
    };
    const observer = new ResizeObserver(update);
    observer.observe(element);
    media.addEventListener("change", update);
    update();
    return () => {
      observer.disconnect();
      media.removeEventListener("change", update);
      root.style.setProperty("--bottom-bar-h", "0px");
    };
  }, []);

  return (
    <div
      ref={ref}
      className={cn(
        "fixed inset-x-0 bottom-0 z-30 border-t border-line bg-white/[.94] px-4 pb-[max(12px,env(safe-area-inset-bottom))] pt-3 backdrop-blur-md",
        "md:static md:z-auto md:border-0 md:bg-transparent md:p-0 md:backdrop-blur-none",
        "no-print",
        className,
      )}
    >
      <div className="mx-auto flex max-w-page items-stretch gap-2 md:gap-3">{children}</div>
    </div>
  );
}
