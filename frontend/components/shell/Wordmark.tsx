import Link from "next/link";

import { cn } from "@/lib/utils";

/** Document-with-check mark on a teal tile, plus the EnigmaDoc wordmark. No emblems, no logos. */
export function BrandMark({ className }: { className?: string }) {
  return (
    <span
      aria-hidden
      className={cn("grid size-9 shrink-0 place-items-center rounded-mark bg-primary", className)}
    >
      <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="#fff" strokeWidth="1.9" strokeLinecap="round" strokeLinejoin="round">
        <path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8z" />
        <path d="M14 3v5h5" />
        <path d="m9 14 2 2 4-4" />
      </svg>
    </span>
  );
}

export function Wordmark({ href = "/", className }: { href?: string; className?: string }) {
  return (
    <Link
      href={href}
      lang="en"
      className={cn(
        "flex min-h-12 items-center gap-2.5 rounded-tile text-[1.25rem] font-extrabold tracking-[-0.02em] text-ink",
        className,
      )}
    >
      <BrandMark />
      <span className="brand-text">EnigmaDoc</span>
    </Link>
  );
}
