import type { Config } from "tailwindcss";
import tailwindcssAnimate from "tailwindcss-animate";

/**
 * Wires the approved "premium civic" tokens (app/globals.css) into Tailwind.
 * Semantic names only: bg, surface, ink, muted, line, primary, accent, danger.
 * The shadcn names (background, foreground, border, input, ring, card,
 * popover, destructive) point at the same variables so components/ui keeps working.
 */
const config: Config = {
  content: ["./app/**/*.{ts,tsx}", "./components/**/*.{ts,tsx}", "./lib/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        bg: "var(--bg)",
        surface: { DEFAULT: "var(--surface)", 2: "var(--surface-2)" },
        ink: "var(--ink)",
        muted: { DEFAULT: "var(--muted)", foreground: "var(--muted)" },
        line: { DEFAULT: "var(--line)", strong: "var(--line-strong)" },
        primary: {
          DEFAULT: "var(--primary)",
          hover: "var(--primary-hover)",
          soft: "var(--primary-soft)",
          line: "var(--primary-line)",
          foreground: "#ffffff",
        },
        accent: {
          DEFAULT: "var(--accent)",
          soft: "var(--accent-soft)",
          line: "var(--accent-line)",
          ink: "var(--accent-ink)",
          foreground: "var(--ink)",
        },
        danger: { DEFAULT: "var(--danger)", soft: "var(--danger-soft)" },

        // shadcn aliases
        background: "var(--bg)",
        foreground: "var(--ink)",
        border: "var(--line)",
        input: "var(--line-strong)",
        ring: "var(--primary)",
        card: { DEFAULT: "var(--surface)", foreground: "var(--ink)" },
        popover: { DEFAULT: "var(--surface)", foreground: "var(--ink)" },
        destructive: { DEFAULT: "var(--danger)", foreground: "#ffffff" },
      },
      borderRadius: {
        mark: "10px",
        tile: "12px",
        btn: "14px",
        card: "16px",
        bubble: "20px",
      },
      boxShadow: {
        1: "var(--shadow-1)",
        2: "var(--shadow-2)",
      },
      fontSize: {
        caption: ["0.9375rem", { lineHeight: "1.4" }],
        small: ["1rem", { lineHeight: "1.45" }],
        body: ["1.125rem", { lineHeight: "1.55" }],
      },
      maxWidth: {
        page: "1120px",
      },
      transitionTimingFunction: {
        civic: "cubic-bezier(.2,.8,.2,1)",
      },
      minHeight: {
        tap: "48px",
        btn: "3.5rem",
        bar: "64px",
      },
    },
  },
  plugins: [tailwindcssAnimate],
};

export default config;
