"use client";

import { useEffect, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import { motion, AnimatePresence } from "framer-motion";
import { CheckCircle2, CreditCard, Landmark, Smartphone, ShieldCheck, Loader2 } from "lucide-react";

import { Stepper } from "@/components/journey/Stepper";
import { getApplication, saveApplication } from "@/lib/applicationStore";
import { getService } from "@/lib/services";

// ─── Payment methods ──────────────────────────────────────────────────────
const METHODS = [
  { id: "UPI",         label: "UPI",         sub: "GPay, PhonePe, Paytm", icon: Smartphone },
  { id: "Card",        label: "Debit / Credit Card", sub: "Visa, Mastercard, RuPay", icon: CreditCard },
  { id: "Net Banking", label: "Net Banking",  sub: "All major banks", icon: Landmark },
] as const;

type MethodId = (typeof METHODS)[number]["id"];

export default function PaymentPage() {
  const params      = useParams<{ serviceId: string }>();
  const router      = useRouter();
  const service     = getService(params.serviceId);

  const [method, setMethod] = useState<MethodId>("UPI");
  const [paying, setPaying] = useState(false);

  // sessionStorage exists only in the browser; reading it during render made the
  // server HTML differ from the first client render (hydration error), so the
  // applicant name is loaded after mount.
  const [applicantName, setApplicantName] = useState("Applicant");
  useEffect(() => {
    setApplicantName(getApplication().fields.fullName ?? "Applicant");
  }, []);

  if (!service) {
    return (
      <main className="mx-auto max-w-3xl px-4 py-8">
        <p className="text-slate-500">Service not found.</p>
      </main>
    );
  }

  const serviceId = service.id;

  const pay = () => {
    setPaying(true);
    window.setTimeout(() => {
      saveApplication({ ...getApplication(), serviceId, paymentStatus: "paid", step: 4 });
      router.push(`/services/${serviceId}/processing`);
    }, 1500);
  };

  return (
    <main className="min-h-screen bg-[#f8fafc] px-4 py-8">
      <div className="mx-auto max-w-md">
        <Stepper current={3} />

        <motion.div
          initial={{ opacity: 0, y: 24 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.45, ease: [0.22, 1, 0.36, 1] }}
          className="mt-8 overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-[0_8px_30px_rgb(0,0,0,0.06)]"
        >
          {/* Header */}
          <div className="border-b border-slate-100 px-6 py-5 flex items-center gap-3">
            <ShieldCheck className="h-5 w-5 text-emerald-500" />
            <div>
              <h1 className="font-bold text-slate-900">Secure Checkout</h1>
              <p className="text-xs text-slate-400">Test mode · No real charges</p>
            </div>
            <span className="ml-auto rounded-full bg-amber-50 border border-amber-200 px-2.5 py-0.5 text-[10px] font-bold text-amber-700">
              DEMO
            </span>
          </div>

          {/* Order summary */}
          <div className="px-6 py-4 bg-slate-50/60 border-b border-slate-100">
            <div className="space-y-2">
              {[
                ["Service",   service.name],
                ["Applicant", applicantName],
              ].map(([label, value]) => (
                <div key={label} className="flex justify-between text-sm">
                  <span className="text-slate-500">{label}</span>
                  <span className="font-medium text-slate-800">{value}</span>
                </div>
              ))}
              <div className="flex justify-between border-t border-dashed border-slate-200 pt-2 mt-2 text-sm font-bold">
                <span className="text-slate-800">Demo Fee</span>
                <span className="text-blue-600">₹50.00</span>
              </div>
            </div>
          </div>

          {/* Payment method tiles */}
          <div className="px-6 py-5 space-y-3">
            <p className="text-xs font-bold uppercase tracking-widest text-slate-400 mb-3">Payment method</p>
            {METHODS.map((m) => {
              const Icon = m.icon;
              const selected = method === m.id;
              return (
                <motion.button
                  key={m.id}
                  type="button"
                  onClick={() => setMethod(m.id)}
                  whileHover={{ scale: 1.01 }}
                  whileTap={{ scale: 0.99 }}
                  className={`w-full flex items-center gap-4 rounded-xl border-2 px-4 py-3.5 text-left transition-all duration-200 ${
                    selected
                      ? "border-blue-500 bg-gradient-to-r from-blue-50 to-indigo-50 shadow-[0_0_0_1px_#2563eb22,0_2px_8px_#2563eb14]"
                      : "border-slate-200 bg-white hover:border-blue-300 hover:shadow-sm"
                  }`}
                >
                  <div className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-xl ${selected ? "bg-blue-600 text-white" : "bg-slate-100 text-slate-500"}`}>
                    <Icon className="h-4 w-4" />
                  </div>
                  <div className="flex-1 min-w-0">
                    <p className={`text-sm font-semibold ${selected ? "text-blue-700" : "text-slate-700"}`}>{m.label}</p>
                    <p className="text-xs text-slate-400">{m.sub}</p>
                  </div>
                  <AnimatePresence>
                    {selected && (
                      <motion.div
                        key="check"
                        initial={{ scale: 0, opacity: 0 }}
                        animate={{ scale: 1, opacity: 1 }}
                        exit={{ scale: 0, opacity: 0 }}
                        transition={{ duration: 0.18 }}
                      >
                        <CheckCircle2 className="h-5 w-5 text-blue-600" />
                      </motion.div>
                    )}
                  </AnimatePresence>
                </motion.button>
              );
            })}
          </div>

          {/* Pay CTA */}
          <div className="px-6 pb-6">
            <motion.button
              type="button"
              onClick={pay}
              disabled={paying}
              whileHover={!paying ? { scale: 1.02 } : undefined}
              whileTap={!paying ? { scale: 0.98 } : undefined}
              className="w-full flex items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-blue-600 to-blue-700 py-3.5 text-sm font-bold text-white shadow-md transition-all disabled:opacity-70"
            >
              {paying ? (
                <>
                  <Loader2 className="h-4 w-4 animate-spin" />
                  Processing payment…
                </>
              ) : (
                `Pay ₹50 via ${method}`
              )}
            </motion.button>
            <p className="mt-2.5 text-center text-[10px] text-slate-400">
              🔒 256-bit SSL encrypted · SSIP sandbox — not a real transaction
            </p>
          </div>
        </motion.div>
      </div>
    </main>
  );
}
