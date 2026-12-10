"use client";

import { RotateCcw, RotateCw, Scan } from "lucide-react";
import {
  forwardRef,
  useEffect,
  useImperativeHandle,
  useRef,
  useState,
  type KeyboardEvent as ReactKeyboardEvent,
  type PointerEvent as ReactPointerEvent,
} from "react";

import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { useLanguage } from "@/lib/LanguageContext";

/** Crop rectangle as fractions (0-1) of the rotated photo. */
type Rect = { x: number; y: number; w: number; h: number };

const DEFAULT_CROP: Rect = { x: 0.04, y: 0.04, w: 0.92, h: 0.92 };
const FULL_CROP: Rect = { x: 0, y: 0, w: 1, h: 1 };
const MIN_SIZE = 0.15;
const MAX_EDGE = 2000; // px; enough for reading, keeps the upload small
const KEY_STEP = 0.02;
const CORNERS = [0, 1, 2, 3] as const; // top-left, top-right, bottom-right, bottom-left
type Corner = (typeof CORNERS)[number];

export type PhotoEditorHandle = {
  /** The rotated and cropped photo as a JPEG file. */
  exportFile: () => Promise<File>;
};

const clamp = (value: number, min: number, max: number) => Math.min(max, Math.max(min, value));

function drawRotated(image: HTMLImageElement, rotation: number): HTMLCanvasElement {
  const scale = Math.min(1, MAX_EDGE / Math.max(image.naturalWidth, image.naturalHeight));
  const width = Math.round(image.naturalWidth * scale);
  const height = Math.round(image.naturalHeight * scale);
  const sideways = rotation % 180 !== 0;
  const canvas = document.createElement("canvas");
  canvas.width = sideways ? height : width;
  canvas.height = sideways ? width : height;
  const context = canvas.getContext("2d");
  if (!context) throw new Error("canvas_unavailable");
  context.translate(canvas.width / 2, canvas.height / 2);
  context.rotate((rotation * Math.PI) / 180);
  context.drawImage(image, -width / 2, -height / 2, width, height);
  return canvas;
}

function moveCorner(rect: Rect, corner: Corner, fx: number, fy: number): Rect {
  let left = rect.x;
  let top = rect.y;
  let right = rect.x + rect.w;
  let bottom = rect.y + rect.h;
  if (corner === 0 || corner === 3) left = clamp(fx, 0, right - MIN_SIZE);
  else right = clamp(fx, left + MIN_SIZE, 1);
  if (corner === 0 || corner === 1) top = clamp(fy, 0, bottom - MIN_SIZE);
  else bottom = clamp(fy, top + MIN_SIZE, 1);
  return { x: left, y: top, w: right - left, h: bottom - top };
}

function cornerPoint(rect: Rect, corner: Corner): { fx: number; fy: number } {
  return {
    fx: corner === 0 || corner === 3 ? rect.x : rect.x + rect.w,
    fy: corner === 0 || corner === 1 ? rect.y : rect.y + rect.h,
  };
}

/** Rotate (90° steps) and crop a document photo before it is checked and read. */
export const PhotoEditor = forwardRef<PhotoEditorHandle, { file: File }>(function PhotoEditor({ file }, ref) {
  const { t } = useLanguage();
  const [image, setImage] = useState<HTMLImageElement | null>(null);
  const [rotation, setRotation] = useState(0);
  const [crop, setCrop] = useState<Rect>(DEFAULT_CROP);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const workRef = useRef<HTMLCanvasElement | null>(null);
  const frameRef = useRef<HTMLDivElement>(null);
  const dragRef = useRef<Corner | null>(null);

  useEffect(() => {
    let cancelled = false;
    const url = URL.createObjectURL(file);
    const element = new Image();
    element.onload = () => {
      if (!cancelled) setImage(element);
    };
    element.src = url;
    return () => {
      cancelled = true;
      URL.revokeObjectURL(url);
    };
  }, [file]);

  useEffect(() => {
    if (!image) return;
    const canvas = drawRotated(image, rotation);
    workRef.current = canvas;
    setPreviewUrl(canvas.toDataURL("image/jpeg", 0.85));
  }, [image, rotation]);

  useImperativeHandle(
    ref,
    () => ({
      exportFile: async () => {
        const work = workRef.current;
        if (!work) return file;
        const sx = Math.round(crop.x * work.width);
        const sy = Math.round(crop.y * work.height);
        const sw = Math.max(1, Math.round(crop.w * work.width));
        const sh = Math.max(1, Math.round(crop.h * work.height));
        const out = document.createElement("canvas");
        out.width = sw;
        out.height = sh;
        out.getContext("2d")?.drawImage(work, sx, sy, sw, sh, 0, 0, sw, sh);
        const blob = await new Promise<Blob | null>((resolve) => out.toBlob(resolve, "image/jpeg", 0.92));
        return blob ? new File([blob], "document.jpg", { type: "image/jpeg" }) : file;
      },
    }),
    [crop, file],
  );

  function rotate(by: 90 | -90) {
    setRotation((current) => (current + by + 360) % 360);
    setCrop(DEFAULT_CROP);
  }

  function pointerToFraction(event: ReactPointerEvent<HTMLElement>) {
    const box = frameRef.current?.getBoundingClientRect();
    if (!box || box.width === 0 || box.height === 0) return null;
    return { fx: clamp((event.clientX - box.left) / box.width, 0, 1), fy: clamp((event.clientY - box.top) / box.height, 0, 1) };
  }

  function onPointerDown(event: ReactPointerEvent<HTMLButtonElement>, corner: Corner) {
    event.preventDefault();
    event.currentTarget.setPointerCapture(event.pointerId);
    dragRef.current = corner;
  }

  function onPointerMove(event: ReactPointerEvent<HTMLButtonElement>) {
    const corner = dragRef.current;
    if (corner === null) return;
    const point = pointerToFraction(event);
    if (point) setCrop((current) => moveCorner(current, corner, point.fx, point.fy));
  }

  function onKeyDown(event: ReactKeyboardEvent<HTMLButtonElement>, corner: Corner) {
    const deltas: Record<string, [number, number]> = {
      ArrowLeft: [-KEY_STEP, 0],
      ArrowRight: [KEY_STEP, 0],
      ArrowUp: [0, -KEY_STEP],
      ArrowDown: [0, KEY_STEP],
    };
    const delta = deltas[event.key];
    if (!delta) return;
    event.preventDefault();
    setCrop((current) => {
      const { fx, fy } = cornerPoint(current, corner);
      return moveCorner(current, corner, fx + delta[0], fy + delta[1]);
    });
  }

  return (
    <div className="flex flex-col gap-3">
      <div className="grid min-h-[280px] place-items-center overflow-hidden rounded-bubble bg-ink p-6">
        {previewUrl ? (
          <div ref={frameRef} className="relative inline-block max-w-full touch-none select-none">
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img src={previewUrl} alt={t("upload.preview")} draggable={false} className="block max-h-[56vh] max-w-full rounded-mark" />
            <div
              aria-hidden
              className="pointer-events-none absolute rounded-[4px] border-2 border-white"
              style={{
                left: `${crop.x * 100}%`,
                top: `${crop.y * 100}%`,
                width: `${crop.w * 100}%`,
                height: `${crop.h * 100}%`,
                boxShadow: "0 0 0 9999px rgba(14, 23, 38, 0.55)",
              }}
            />
            {CORNERS.map((corner) => {
              const { fx, fy } = cornerPoint(crop, corner);
              return (
                <button
                  key={corner}
                  type="button"
                  aria-label={t("upload.cropHandle", { n: corner + 1 })}
                  onPointerDown={(event) => onPointerDown(event, corner)}
                  onPointerMove={onPointerMove}
                  onPointerUp={() => (dragRef.current = null)}
                  onPointerCancel={() => (dragRef.current = null)}
                  onKeyDown={(event) => onKeyDown(event, corner)}
                  className="absolute grid size-12 -translate-x-1/2 -translate-y-1/2 cursor-grab touch-none place-items-center rounded-full active:cursor-grabbing"
                  style={{ left: `${fx * 100}%`, top: `${fy * 100}%` }}
                >
                  <span aria-hidden className="size-6 rounded-full border-[3px] border-white bg-accent shadow-1" />
                </button>
              );
            })}
          </div>
        ) : (
          <Skeleton className="h-[240px] w-full max-w-[420px] rounded-tile bg-white/10" />
        )}
      </div>
      <div className="flex flex-wrap gap-2">
        <Button type="button" size="sm" variant="secondary" onClick={() => rotate(-90)} disabled={!previewUrl}>
          <RotateCcw aria-hidden />
          {t("upload.rotateLeft")}
        </Button>
        <Button type="button" size="sm" variant="secondary" onClick={() => rotate(90)} disabled={!previewUrl}>
          <RotateCw aria-hidden />
          {t("upload.rotateRight")}
        </Button>
        <Button type="button" size="sm" variant="ghost" onClick={() => setCrop(FULL_CROP)} disabled={!previewUrl}>
          <Scan aria-hidden />
          {t("upload.cropReset")}
        </Button>
      </div>
    </div>
  );
});
