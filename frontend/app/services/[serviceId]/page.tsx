"use client";

import {
  useRef,
  useState,
  type ChangeEvent,
  type DragEvent,
} from "react";
import { useParams, useRouter } from "next/navigation";
import { motion, AnimatePresence } from "framer-motion";
import {
  CheckCircle2,
  Lock,
  ArrowRight,
  UploadCloud,
  FileText,
  X,
} from "lucide-react";

import { ChatInterface } from "@/components/chat/ChatInterface";
import { Stepper } from "@/components/journey/Stepper";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { saveApplication, type ApplicationState } from "@/lib/applicationStore";
import { getService, type ServiceField } from "@/lib/services";

// ─── Animation variants ───────────────────────────────────────────────────
const fadeSlide = {
  hidden: { opacity: 0, y: 16 },
  show:   { opacity: 1, y: 0, transition: { duration: 0.4, ease: "easeOut" as const } },
};

export default function ServiceDetailsPage() {
  const params  = useParams<{ serviceId: string }>();
  const router  = useRouter();
  const service = getService(params.serviceId);

  const [fields,     setFields]     = useState<Record<string, string>>({});
  const [file,       setFile]       = useState<File | null>(null);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [dragging,   setDragging]   = useState(false);
  const fileInputRef = useRef<HTMLInputElement>(null);

  if (!service) {
    return (
      <main className="mx-auto max-w-3xl px-4 py-8">
        <p className="text-slate-500">Service not found.</p>
      </main>
    );
  }

  const serviceId     = service.id;
  const existingFields = service.fields.filter((f) => f.source === "ocr");
  const updateFields   = service.fields.filter((f) => f.source === "manual");

  const updateField = (key: string, value: string) =>
    setFields((cur) => ({ ...cur, [key]: value }));

  const selectFile = (next: File) => {
    setFile(next);
    if (previewUrl) URL.revokeObjectURL(previewUrl);
    setPreviewUrl(next.type.startsWith("image/") ? URL.createObjectURL(next) : null);
  };

  const handleDrop = (e: DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    setDragging(false);
    const dropped = e.dataTransfer.files.item(0);
    if (dropped) selectFile(dropped);
  };

  const handleFileChange = (e: ChangeEvent<HTMLInputElement>) => {
    const chosen = e.target.files?.item(0);
    if (chosen) selectFile(chosen);
    e.target.value = "";
  };

  const proceedToPayment = () => {
    const application: ApplicationState = {
      serviceId,
      fields,
      step: 3,
      paymentStatus: "pending",
      workerStatus: "idle",
      refId: null,
    };
    saveApplication(application);
    router.push(`/services/${serviceId}/payment`);
  };

  // ── Field renderer ───────────────────────────────────────────────────────
  const renderExistingField = (field: ServiceField) => (
    <div key={field.key} className="space-y-1.5">
      <Label htmlFor={`ex-${field.key}`} className="flex items-center gap-1.5 text-xs font-semibold text-slate-500 uppercase tracking-wide">
        <CheckCircle2 className="h-3.5 w-3.5 text-emerald-500" />
        {field.label}
      </Label>
      <div className="flex items-center gap-2 rounded-xl border border-slate-200 bg-slate-50/80 px-3 py-2.5">
        <Lock className="h-3.5 w-3.5 shrink-0 text-slate-400" />
        <span className="flex-1 text-sm text-slate-400 italic">
          {fields[field.key] || "Auto-filled from document"}
        </span>
      </div>
    </div>
  );

  const renderUpdateField = (field: ServiceField) => (
    <div key={field.key} className="space-y-1.5">
      <Label htmlFor={field.key} className="text-sm font-semibold text-slate-700">
        {field.label}
        {field.required ? <span className="ml-1 text-red-500">*</span> : null}
      </Label>
      <Input
        id={field.key}
        value={fields[field.key] ?? ""}
        inputMode={field.inputMode}
        placeholder={`Enter ${field.label.toLowerCase()}`}
        onChange={(e) => updateField(field.key, e.target.value)}
        className="h-11 rounded-xl border-slate-200 bg-white text-sm shadow-[0_1px_2px_rgb(0,0,0,0.04)] focus:border-blue-500 focus:ring-2 focus:ring-blue-500/20 transition-all"
      />
    </div>
  );

  return (
    <div className="min-h-screen bg-[#f8fafc] text-slate-900">

      {/* ── Sticky header ─────────────────────────────────────────────────── */}
      <header className="sticky top-0 z-40 ed-nav-glass px-5 py-3.5">
        <div className="mx-auto max-w-6xl">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-3">
              <span className="flex h-7 w-7 items-center justify-center rounded-lg bg-blue-600 text-white font-black text-xs">E</span>
              <span className="font-semibold text-slate-700">{service.name}</span>
            </div>
            <span className="ed-badge-demo hidden sm:block">SSIP DEMO</span>
          </div>
          <div className="mt-3">
            <Stepper current={2} />
          </div>
        </div>
      </header>

      {/* ── Two-column layout ─────────────────────────────────────────────── */}
      <main className="mx-auto grid max-w-6xl gap-6 px-5 py-8 lg:grid-cols-[1fr_420px]">

        {/* ══ LEFT — AI Assistant + Upload ════════════════════════════════ */}
        <motion.section
          initial="hidden"
          animate="show"
          variants={{ show: { transition: { staggerChildren: 0.12 } } }}
          className="flex flex-col gap-5"
        >
          {/* AI Chat */}
          <motion.div variants={fadeSlide} className="rounded-2xl border border-slate-200 bg-white shadow-[0_4px_16px_rgb(0,0,0,0.05)] overflow-hidden">
            <div className="border-b border-slate-100 px-5 py-3.5 flex items-center gap-2.5">
              <span className="flex h-6 w-6 items-center justify-center rounded-lg bg-blue-600 text-white text-[10px] font-black">G</span>
              <span className="text-sm font-semibold text-slate-800">Gemini AI Assistant</span>
              <span className="ml-auto flex items-center gap-1 text-[10px] font-semibold text-emerald-600">
                <span className="h-1.5 w-1.5 rounded-full bg-emerald-500 animate-pulse" />
                Live
              </span>
            </div>
            <div className="h-[360px]">
              <ChatInterface />
            </div>
          </motion.div>

          {/* Document Upload */}
          <motion.div variants={fadeSlide} className="rounded-2xl border border-slate-200 bg-white p-5 shadow-[0_4px_16px_rgb(0,0,0,0.05)]">
            <h2 className="mb-4 flex items-center gap-2 text-sm font-bold text-slate-800 uppercase tracking-wide">
              <UploadCloud className="h-4 w-4 text-blue-600" />
              Document Upload (OCR)
            </h2>

            <AnimatePresence mode="wait">
              {file ? (
                <motion.div
                  key="preview"
                  initial={{ opacity: 0, scale: 0.96 }}
                  animate={{ opacity: 1, scale: 1 }}
                  exit={{ opacity: 0, scale: 0.96 }}
                  transition={{ duration: 0.25 }}
                  className="relative rounded-xl border border-slate-200 overflow-hidden"
                >
                  {previewUrl ? (
                    // eslint-disable-next-line @next/next/no-img-element
                    <img
                      src={previewUrl}
                      alt="Document preview"
                      className="max-h-44 w-full object-contain"
                    />
                  ) : (
                    <div className="flex items-center gap-3 p-4 bg-slate-50">
                      <FileText className="h-8 w-8 text-slate-400 shrink-0" />
                      <div>
                        <p className="text-sm font-medium text-slate-700 truncate max-w-[220px]">{file.name}</p>
                        <p className="text-xs text-slate-400">{(file.size / 1024).toFixed(1)} KB</p>
                      </div>
                    </div>
                  )}
                  <div className="border-t border-slate-100 px-4 py-2 flex items-center justify-between">
                    <p className="text-xs text-slate-500 truncate max-w-[200px]">{file.name}</p>
                    <button
                      type="button"
                      onClick={() => { setFile(null); setPreviewUrl(null); }}
                      className="rounded-lg p-1 text-slate-400 hover:bg-slate-100 hover:text-slate-600 transition-colors"
                      aria-label="Remove file"
                    >
                      <X className="h-3.5 w-3.5" />
                    </button>
                  </div>
                </motion.div>
              ) : (
                <motion.div
                  key="dropzone"
                  initial={{ opacity: 0 }}
                  animate={{ opacity: 1 }}
                  exit={{ opacity: 0 }}
                  role="button"
                  tabIndex={0}
                  onClick={() => fileInputRef.current?.click()}
                  onKeyDown={(e) => { if (e.key === "Enter" || e.key === " ") fileInputRef.current?.click(); }}
                  onDragOver={(e) => { e.preventDefault(); setDragging(true); }}
                  onDragLeave={() => setDragging(false)}
                  onDrop={handleDrop}
                  className={`cursor-pointer rounded-xl border-2 border-dashed p-8 text-center transition-all duration-200 ${
                    dragging
                      ? "border-blue-400 bg-blue-50/60 scale-[1.01]"
                      : "border-slate-200 bg-slate-50/40 hover:border-blue-400 hover:bg-blue-50/30"
                  }`}
                >
                  <UploadCloud className={`mx-auto h-8 w-8 transition-colors ${dragging ? "text-blue-500" : "text-slate-300"}`} />
                  <p className="mt-2.5 text-sm font-medium text-slate-600">
                    Drop your document here or{" "}
                    <span className="text-blue-600 underline underline-offset-2">browse</span>
                  </p>
                  <p className="mt-1 text-xs text-slate-400">PNG, JPG or PDF — max 10 MB</p>
                </motion.div>
              )}
            </AnimatePresence>

            <input
              ref={fileInputRef}
              type="file"
              accept="image/*,.pdf"
              className="hidden"
              onChange={handleFileChange}
            />
          </motion.div>
        </motion.section>

        {/* ══ RIGHT — Details Form ════════════════════════════════════════ */}
        <motion.section
          initial={{ opacity: 0, x: 20 }}
          animate={{ opacity: 1, x: 0 }}
          transition={{ duration: 0.5, delay: 0.15, ease: [0.22, 1, 0.36, 1] }}
          className="relative flex flex-col gap-5"
        >
          {/* Top block: Verified Existing Details */}
          <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-[0_4px_16px_rgb(0,0,0,0.05)]">
            <div className="mb-4 flex items-center gap-2">
              <CheckCircle2 className="h-4 w-4 text-emerald-500" />
              <h2 className="text-sm font-bold uppercase tracking-wide text-slate-600">
                Verified Existing Details
              </h2>
              <span className="ml-auto rounded-full bg-emerald-50 px-2 py-0.5 text-[10px] font-semibold text-emerald-700 border border-emerald-200">
                OCR-Verified
              </span>
            </div>
            <div className="space-y-3">
              {existingFields.map(renderExistingField)}
            </div>
          </div>

          {/* Bottom block: Details to Update */}
          <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-[0_4px_16px_rgb(0,0,0,0.05)]">
            <div className="mb-4 flex items-center gap-2">
              <div className="h-4 w-4 rounded-full bg-blue-600" />
              <h2 className="text-sm font-bold uppercase tracking-wide text-slate-700">
                Details to Update
              </h2>
            </div>
            <div className="space-y-4">
              {updateFields.map(renderUpdateField)}
            </div>
          </div>

          {/* Floating CTA */}
          <div className="sticky bottom-4">
            <motion.button
              type="button"
              onClick={proceedToPayment}
              whileHover={{ scale: 1.02 }}
              whileTap={{ scale: 0.98 }}
              className="ed-cta-pulse w-full rounded-2xl bg-gradient-to-r from-blue-600 to-blue-700 px-6 py-4 text-sm font-bold text-white shadow-lg flex items-center justify-center gap-2 transition-all"
            >
              Proceed to Payment
              <ArrowRight className="h-4 w-4" />
            </motion.button>
            <p className="mt-2 text-center text-[10px] text-slate-400">
              Demo fee: ₹{service.demoFee} · Secure sandbox · No real charges
            </p>
          </div>
        </motion.section>
      </main>
    </div>
  );
}
