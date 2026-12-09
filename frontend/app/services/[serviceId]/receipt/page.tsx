"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { motion } from "framer-motion";
import { CheckCircle2, Download, Home, Printer } from "lucide-react";

import { Stepper } from "@/components/journey/Stepper";
import { getApplication, type ApplicationState } from "@/lib/applicationStore";
import { getService } from "@/lib/services";

// ─── Mock QR-code SVG (data URI pattern) ─────────────────────────────────
function MockQR({ size = 80 }: { size?: number }) {
  // Deterministic grid of squares — visual mock only
  const cells = [
    [1,1,1,1,1,1,1,0,1,0,0,1,0,1,1,1,1,1,1,1,1],
    [1,0,0,0,0,0,1,0,0,1,1,0,1,0,1,0,0,0,0,0,1],
    [1,0,1,1,1,0,1,0,1,0,1,1,0,0,1,0,1,1,1,0,1],
    [1,0,1,1,1,0,1,0,0,0,1,0,1,0,1,0,1,1,1,0,1],
    [1,0,1,1,1,0,1,0,1,1,0,1,0,0,1,0,1,1,1,0,1],
    [1,0,0,0,0,0,1,0,0,1,1,0,0,0,1,0,0,0,0,0,1],
    [1,1,1,1,1,1,1,0,1,0,1,0,1,0,1,1,1,1,1,1,1],
    [0,0,0,0,0,0,0,0,1,1,0,1,0,0,0,0,0,0,0,0,0],
    [1,0,1,1,0,1,1,1,0,0,1,0,1,1,1,0,1,1,0,1,0],
    [0,1,0,0,1,0,0,0,1,0,0,1,0,0,0,1,0,0,1,0,1],
    [1,0,1,0,0,1,1,0,0,1,1,0,1,1,0,0,1,0,1,0,0],
    [0,1,0,1,0,0,0,1,0,0,1,1,0,0,1,0,0,1,0,1,1],
    [1,0,0,0,1,0,1,0,1,0,0,0,1,1,1,0,0,0,1,0,1],
    [0,0,0,0,0,0,0,0,1,1,0,1,0,0,0,1,0,1,0,0,0],
    [1,1,1,1,1,1,1,0,0,0,1,0,1,0,1,0,0,1,1,0,1],
    [1,0,0,0,0,0,1,0,1,0,0,1,0,0,0,1,1,0,0,1,0],
    [1,0,1,1,1,0,1,0,0,1,1,0,1,0,1,0,1,0,1,0,1],
    [1,0,1,1,1,0,1,0,1,0,0,0,0,1,0,1,0,0,0,1,0],
    [1,0,1,1,1,0,1,0,0,1,0,1,0,0,1,0,1,1,0,0,1],
    [1,0,0,0,0,0,1,0,1,0,1,0,1,1,0,1,0,0,1,0,0],
    [1,1,1,1,1,1,1,0,0,0,0,1,0,0,1,0,1,0,0,1,1],
  ];
  const cell = size / cells.length;
  return (
    <svg width={size} height={size} viewBox={`0 0 ${size} ${size}`} xmlns="http://www.w3.org/2000/svg">
      {cells.map((row, ri) =>
        row.map((val, ci) =>
          val ? (
            <rect
              key={`${ri}-${ci}`}
              x={ci * cell}
              y={ri * cell}
              width={cell - 0.5}
              height={cell - 0.5}
              fill="#0f172a"
              rx="0.4"
            />
          ) : null,
        ),
      )}
    </svg>
  );
}

function Row({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex justify-between py-1.5 text-sm">
      <span className="text-slate-500">{label}</span>
      <span className="font-semibold text-slate-800">{value}</span>
    </div>
  );
}

export default function ReceiptPage() {
  const router = useRouter();

  // sessionStorage and the clock exist only in the browser. Reading them during
  // render made the server HTML differ from the first client render (hydration
  // error on reload), so both are read after mount.
  const [application, setApplication] = useState<ApplicationState | null>(null);
  const [issuedAt, setIssuedAt] = useState<Date | null>(null);
  useEffect(() => {
    setApplication(getApplication());
    setIssuedAt(new Date());
  }, []);

  const service       = application ? getService(application.serviceId) : undefined;
  const applicantName = application?.fields.fullName ?? "Applicant";
  const refId         = application?.refId ?? null;

  const dateStr = issuedAt
    ? issuedAt.toLocaleDateString("en-IN", { day: "2-digit", month: "short", year: "numeric" })
    : "—";
  const timeStr = issuedAt
    ? issuedAt.toLocaleTimeString("en-IN", { hour: "2-digit", minute: "2-digit" })
    : "—";

  return (
    <main className="min-h-screen bg-[#f8fafc] px-4 py-8">
      <div className="mx-auto max-w-md">
        <Stepper current={5} />

        <motion.div
          initial={{ opacity: 0, y: 28, scale: 0.98 }}
          animate={{ opacity: 1, y: 0, scale: 1 }}
          transition={{ duration: 0.5, ease: [0.22, 1, 0.36, 1] }}
          className="mt-8 overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-[0_12px_40px_rgb(0,0,0,0.08)]"
          id="receipt-ticket"
        >
          {/* Success header */}
          <div className="bg-gradient-to-r from-emerald-500 to-teal-500 px-6 py-5 text-white text-center">
            <motion.div
              initial={{ scale: 0, rotate: -20 }}
              animate={{ scale: 1, rotate: 0 }}
              transition={{ type: "spring", stiffness: 300, damping: 22, delay: 0.2 }}
              className="flex justify-center"
            >
              <CheckCircle2 className="h-10 w-10" />
            </motion.div>
            <h1 className="mt-2 text-lg font-black tracking-tight">Payment Successful</h1>
            <p className="text-xs text-emerald-100">Demo acknowledgement · SSIP Sandbox</p>
          </div>

          {/* Ref badge */}
          <div className="flex justify-center -mt-4">
            <span className="rounded-xl border border-slate-200 bg-white px-4 py-1.5 text-xs font-mono font-bold text-slate-700 shadow-sm">
              {refId ?? "DEMO-——"}
            </span>
          </div>

          {/* Main receipt body */}
          <div className="px-6 pt-4 pb-0">
            <div className="divide-y divide-dashed divide-slate-100">
              <Row label="Reference ID"       value={refId ?? "—"} />
              <Row label="Service"            value={service?.name ?? application?.serviceId ?? "—"} />
              <Row label="Applicant"          value={applicantName} />
              <Row label="Department"         value={service?.department ?? "—"} />
              <Row label="Amount Paid"        value="₹50.00" />
              <Row label="Date"               value={dateStr} />
              <Row label="Time"               value={timeStr} />
              <Row label="Status"             value="✓ Submitted to Sandbox" />
            </div>
          </div>

          {/* Dashed separator */}
          <div className="relative mx-6 my-5">
            <div className="ed-ticket-dash" />
          </div>

          {/* QR + note */}
          <div className="flex items-center gap-5 px-6 pb-6">
            <div className="shrink-0 rounded-xl border border-slate-200 p-2">
              <MockQR size={72} />
            </div>
            <div>
              <p className="text-xs font-semibold text-slate-700">Scan to verify</p>
              <p className="mt-1 text-[10px] leading-relaxed text-slate-400">
                This is a demo acknowledgement issued by the SSIP
                sandbox environment and is not a legally valid government
                document.
              </p>
            </div>
          </div>

          {/* Government-style disclaimer — visible in print */}
          <div className="border-t border-dashed border-slate-200 mx-6 my-0" />
          <div className="px-6 py-4 bg-slate-50/60">
            <p className="text-[9px] leading-[1.5] text-slate-400 text-center">
              <span className="font-semibold text-slate-500">OFFICIAL SANDBOX ACKNOWLEDGEMENT</span>
              {" · "}This document is generated by the EnigmaDoc AI SSIP demonstration environment and does NOT constitute
              a legally valid government record. No data submitted via this portal is stored, transmitted, or shared
              with any government body. All submissions are ephemeral and limited to the SSIP evaluation sandbox.
              Reference ID {refId ?? "—"} is for demonstration purposes only.
              Issued: {dateStr} {timeStr} IST.
            </p>
          </div>

          {/* Action buttons */}
          <div className="border-t border-slate-100 px-6 py-4 flex gap-3 no-print">
            <button
              type="button"
              onClick={() => window.print()}
              className="flex flex-1 items-center justify-center gap-1.5 rounded-xl border border-slate-200 py-2.5 text-sm font-semibold text-slate-700 hover:bg-slate-50 transition-colors"
            >
              <Printer className="h-4 w-4" /> Print
            </button>
            <button
              type="button"
              onClick={() => window.print()}
              className="flex flex-1 items-center justify-center gap-1.5 rounded-xl bg-blue-600 py-2.5 text-sm font-bold text-white hover:bg-blue-700 transition-colors"
            >
              <Download className="h-4 w-4" /> Save PDF
            </button>
          </div>
        </motion.div>

        {/* Return home */}
        <motion.button
          type="button"
          onClick={() => router.push("/")}
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          transition={{ delay: 0.5 }}
          className="mt-4 flex w-full items-center justify-center gap-2 rounded-xl border border-slate-200 bg-white py-3 text-sm font-medium text-slate-600 hover:bg-slate-50 transition-colors no-print"
        >
          <Home className="h-4 w-4" />
          Return to Home
        </motion.button>
      </div>
    </main>
  );
}
