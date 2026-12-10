import type { Metadata, Viewport } from "next";

import "./globals.css";
import { muktaDevanagari, muktaGujarati } from "./fonts";

import { DemoBanner } from "@/components/shell/DemoBanner";
import { LanguagePicker } from "@/components/shell/LanguagePicker";
import { Providers } from "@/components/shell/Providers";
import { PwaSetup } from "@/components/shell/PwaSetup";
import { SiteFooter } from "@/components/shell/SiteFooter";
import { SiteHeader } from "@/components/shell/SiteHeader";
import { SkipLink } from "@/components/shell/SkipLink";

export const metadata: Metadata = {
  title: "EnigmaDoc",
  icons: { icon: "/icons/icon.svg" },
  description:
    "EnigmaDoc helps citizens read documents, check them with records and prepare government applications in Gujarati, Hindi or English. SSIP 2.0 proof of concept; demo / sandbox only.",
};

export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
  themeColor: "#FAF9F6",
};

/**
 * Runs before first paint: applies the remembered text size and language, and
 * covers the page (html.needs-lang) until the language picker mounts on a first visit.
 */
const PRE_PAINT = `(function(){try{var d=document.documentElement;var s=localStorage.getItem("text-size");if(s==="1"||s==="2")d.setAttribute("data-size",s);var l=localStorage.getItem("preferred-language");if(l==="en"||l==="hi"||l==="gu"){d.lang=l}else{d.classList.add("needs-lang")}}catch(e){}})();`;

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en" suppressHydrationWarning className={`${muktaDevanagari.variable} ${muktaGujarati.variable}`}>
      <head>
        <script dangerouslySetInnerHTML={{ __html: PRE_PAINT }} />
      </head>
      <body className="min-h-screen bg-bg text-ink antialiased">
        <Providers>
          <SkipLink />
          <DemoBanner />
          <SiteHeader />
          <main id="content" tabIndex={-1} className="outline-none">
            {children}
          </main>
          <SiteFooter />
          <LanguagePicker />
          <PwaSetup />
        </Providers>
      </body>
    </html>
  );
}
