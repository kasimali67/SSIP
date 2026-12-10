"use client";

import { AnimatePresence, motion } from "framer-motion";
import { ArrowRight, Camera, Lock, RefreshCw, ScanLine, Sparkle, Sun, Upload } from "lucide-react";
import { useRouter } from "next/navigation";
import { useEffect, useRef, useState, type ChangeEvent, type DragEvent } from "react";

import { ConfidenceField } from "@/components/civic/ConfidenceField";
import { ErrorState, SkeletonCard } from "@/components/common/States";
import { BottomActionBar } from "@/components/shell/BottomActionBar";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { extractOcr } from "@/lib/api";
import type { TranslationKey } from "@/lib/i18n/dictionaries";
import { useLanguage } from "@/lib/LanguageContext";
import { fadeUp, quick } from "@/lib/motion";
import { cn } from "@/lib/utils";
import { savePendingFields, toLast4 } from "@/lib/verificationStore";

interface VerificationFields {
  name: string;
  dob: string;
  idNumber: string;
}

type FieldKey = keyof VerificationFields;

const TIPS: Array<{ icon: typeof Sun; key: TranslationKey }> = [
  { icon: Sun, key: "upload.tips.light" },
  { icon: ScanLine, key: "upload.tips.corners" },
  { icon: Sparkle, key: "upload.tips.glare" },
];

/** Marigold corner guides of the camera frame (the only decorative use of the accent). */
function Corners() {
  const base = "pointer-events-none absolute size-9 border-[4px] border-accent";
  return (
    <>
      <span aria-hidden className={cn(base, "left-5 top-12 rounded-tl-btn border-b-0 border-r-0")} />
      <span aria-hidden className={cn(base, "right-5 top-12 rounded-tr-btn border-b-0 border-l-0")} />
      <span aria-hidden className={cn(base, "bottom-5 left-5 rounded-bl-btn border-r-0 border-t-0")} />
      <span aria-hidden className={cn(base, "bottom-5 right-5 rounded-br-btn border-l-0 border-t-0")} />
    </>
  );
}

/**
 * Upload with camera: choose or take a photo, the backend reads it (POST /api/ocr/extract),
 * the person checks and corrects every field, then confirms. Only the last 4 ID digits are kept.
 */
export function DocumentUpload() {
  const router = useRouter();
  const { t } = useLanguage();
  const [file, setFile] = useState<File | null>(null);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [fields, setFields] = useState<VerificationFields | null>(null);
  const [confidences, setConfidences] = useState<Record<FieldKey, number> | null>(null);
  const [loading, setLoading] = useState(false);
  const [failed, setFailed] = useState(false);
  const [dragging, setDragging] = useState(false);

  const fileInputRef = useRef<HTMLInputElement>(null);
  const cameraInputRef = useRef<HTMLInputElement>(null);

  useEffect(() => () => {
    if (previewUrl) URL.revokeObjectURL(previewUrl);
  }, [previewUrl]);

  function selectFile(nextFile: File) {
    setFile(nextFile);
    setFields(null);
    setConfidences(null);
    setFailed(false);
    setPreviewUrl(nextFile.type.startsWith("image/") ? URL.createObjectURL(nextFile) : null);
  }

  function handleDrop(event: DragEvent<HTMLDivElement>) {
    event.preventDefault();
    setDragging(false);
    const dropped = event.dataTransfer.files.item(0);
    if (dropped) selectFile(dropped);
  }

  function handleInputChange(event: ChangeEvent<HTMLInputElement>) {
    const chosen = event.target.files?.item(0);
    if (chosen) selectFile(chosen);
    event.target.value = "";
  }

  async function handleExtract() {
    if (!file) return;
    setLoading(true);
    setFailed(false);
    try {
      const result = await extractOcr(file);
      setFields({
        name: result.name.value ?? "",
        dob: result.dob.value ?? "",
        idNumber: result.id_number.value ?? "",
      });
      setConfidences({
        name: result.name.confidence,
        dob: result.dob.confidence,
        idNumber: result.id_number.confidence,
      });
    } catch {
      setFailed(true);
    } finally {
      setLoading(false);
    }
  }

  function updateField(key: FieldKey, value: string) {
    setFields((current) => (current ? { ...current, [key]: value } : current));
  }

  function handleConfirm() {
    if (!fields || !confidences) return;
    savePendingFields({
      name: { value: fields.name, confidence: confidences.name },
      dob: { value: fields.dob, confidence: confidences.dob },
      id_last4: { value: toLast4(fields.idNumber), confidence: confidences.idNumber },
    });
    router.push("/verify");
  }

  const hasResult = fields !== null && confidences !== null;

  return (
    <div className="flex flex-col gap-6">
      {!hasResult ? (
        <div className="grid gap-6 md:grid-cols-[minmax(0,1fr)_280px] md:items-start">
          {/* Viewfinder / drop zone */}
          <div
            role="button"
            tabIndex={0}
            aria-label={t("upload.viewfinder")}
            onClick={() => fileInputRef.current?.click()}
            onKeyDown={(event) => {
              if (event.key === "Enter" || event.key === " ") {
                event.preventDefault();
                fileInputRef.current?.click();
              }
            }}
            onDragOver={(event) => {
              event.preventDefault();
              setDragging(true);
            }}
            onDragLeave={() => setDragging(false)}
            onDrop={handleDrop}
            className={cn(
              "relative grid aspect-[4/3.3] cursor-pointer place-items-center overflow-hidden rounded-bubble bg-ink transition-[box-shadow] duration-200 ease-civic",
              dragging && "ring-4 ring-accent ring-offset-2",
            )}
          >
            <span className="absolute left-1/2 top-3 z-10 -translate-x-1/2 whitespace-nowrap rounded-full bg-ink/70 px-3.5 py-1.5 text-caption font-semibold text-white">
              {t("upload.hint")}
            </span>
            <Corners />
            <AnimatePresence mode="wait">
              {previewUrl ? (
                // eslint-disable-next-line @next/next/no-img-element
                <motion.img
                  key={previewUrl}
                  src={previewUrl}
                  alt={t("upload.preview")}
                  initial={{ opacity: 0 }}
                  animate={{ opacity: 1 }}
                  exit={{ opacity: 0 }}
                  transition={quick}
                  className="max-h-[78%] max-w-[82%] rounded-tile object-contain"
                />
              ) : (
                <motion.div
                  key="empty"
                  initial={{ opacity: 0 }}
                  animate={{ opacity: 1 }}
                  exit={{ opacity: 0 }}
                  className="flex flex-col items-center gap-2 px-8 pt-8 text-center text-white/80"
                >
                  <Upload aria-hidden className="size-8" />
                  <span className="text-small font-semibold">{file ? file.name : t("upload.drop")}</span>
                  <span className="text-caption text-white/70">{t("upload.types")}</span>
                </motion.div>
              )}
            </AnimatePresence>
          </div>

          <div className="flex flex-col gap-4">
            <ul className="grid grid-cols-3 gap-2 md:grid-cols-1">
              {TIPS.map(({ icon: Icon, key }) => (
                <li
                  key={key}
                  className="flex flex-col items-center gap-1 rounded-btn border border-line bg-surface px-1.5 py-3 text-center text-caption font-semibold leading-snug md:flex-row md:gap-3 md:px-4 md:text-left"
                >
                  <Icon aria-hidden className="size-[22px] shrink-0 text-primary" />
                  {t(key)}
                </li>
              ))}
            </ul>
            <p className="flex items-start gap-2.5 rounded-btn bg-primary-soft px-3.5 py-3 text-small text-ink">
              <Lock aria-hidden className="mt-0.5 size-5 shrink-0 text-primary" />
              {t("upload.privacyLast4")}
            </p>
          </div>
        </div>
      ) : null}

      <input ref={fileInputRef} type="file" accept="image/*" className="hidden" onChange={handleInputChange} />
      <input
        ref={cameraInputRef}
        type="file"
        accept="image/*"
        capture="environment"
        className="hidden"
        onChange={handleInputChange}
      />

      {loading ? (
        <div className="flex flex-col gap-3" aria-live="polite">
          <p className="text-body font-semibold text-ink">{t("upload.reading")}</p>
          <SkeletonCard lines={3} />
        </div>
      ) : null}

      {failed && !loading ? <ErrorState body={t("upload.error")} onRetry={handleExtract} /> : null}

      {hasResult ? (
        <motion.div variants={fadeUp} initial="hidden" animate="show">
          <Card className="flex flex-col gap-4 p-4 md:p-6">
            <div className="flex flex-col gap-1">
              <h2 className="type-h3 text-ink">{t("upload.check.title")}</h2>
              <p className="text-small text-muted">{t("upload.check.body")}</p>
            </div>
            <ConfidenceField id="name" labelKey="fields.name" value={fields.name} confidence={confidences.name} onChange={(value) => updateField("name", value)} />
            <ConfidenceField id="dob" labelKey="fields.dob" value={fields.dob} confidence={confidences.dob} onChange={(value) => updateField("dob", value)} />
            <ConfidenceField
              id="idNumber"
              labelKey="fields.idLast4"
              value={fields.idNumber}
              confidence={confidences.idNumber}
              inputMode="numeric"
              onChange={(value) => updateField("idNumber", value)}
            />
          </Card>
        </motion.div>
      ) : null}

      <BottomActionBar>
        {hasResult ? (
          <>
            <Button variant="secondary" onClick={() => fileInputRef.current?.click()} aria-label={t("upload.change")}>
              <RefreshCw aria-hidden />
              <span className="max-md:hidden">{t("upload.change")}</span>
            </Button>
            <Button onClick={handleConfirm} className="flex-1 md:flex-none">
              {t("actions.confirm")}
              <ArrowRight aria-hidden />
            </Button>
          </>
        ) : file ? (
          <>
            <Button variant="secondary" onClick={() => fileInputRef.current?.click()} aria-label={t("upload.change")}>
              <RefreshCw aria-hidden />
              <span className="max-md:hidden">{t("upload.change")}</span>
            </Button>
            <Button onClick={handleExtract} disabled={loading} className="flex-1 md:flex-none">
              <ScanLine aria-hidden />
              {loading ? t("upload.reading") : t("upload.read")}
            </Button>
          </>
        ) : (
          <>
            <Button variant="secondary" onClick={() => fileInputRef.current?.click()}>
              <Upload aria-hidden />
              {t("upload.file")}
            </Button>
            <Button onClick={() => cameraInputRef.current?.click()} className="flex-1 md:flex-none">
              <Camera aria-hidden />
              {t("upload.camera")}
            </Button>
          </>
        )}
      </BottomActionBar>
    </div>
  );
}
