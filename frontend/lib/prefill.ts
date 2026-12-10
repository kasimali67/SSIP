/**
 * PDF pre-fill (round 2, feature `pdf_prefill`): a practice copy of the citizen's details on
 * a clearly labelled SPECIMEN template, made in the browser with pdf-lib. It is a download
 * only: the citizen copies the details onto the official form and submits it themselves.
 * EnigmaDoc never submits anything to a real portal.
 *
 * pdf-lib's standard fonts cover Latin letters only and pdf-lib does not shape Gujarati or
 * Devanagari, so labels are English and a value in another script is left blank with
 * "write by hand" instead of printing broken letters (see DECISIONS.md, Phase 5).
 *
 * No runtime imports besides pdf-lib, so `node --experimental-strip-types --test` can load it.
 */
import { degrees, PDFDocument, rgb, StandardFonts, type PDFFont, type PDFPage } from "pdf-lib";

export interface PrefillField {
  /** English label (the template is English). */
  label: string;
  value: string;
}

export interface PrefillInput {
  /** English service name, e.g. "Ration card". */
  serviceTitle: string;
  fields: PrefillField[];
  /** Date the copy was prepared, already formatted. */
  preparedOn: string;
}

export interface PrefillResult {
  bytes: Uint8Array;
  /** Labels whose value is in a script the PDF cannot print; the citizen writes these by hand. */
  handwritten: string[];
}

export const HANDWRITE_NOTE = "(write by hand)";

/** Characters the WinAnsi-encoded standard fonts can print. */
export function isPrintableLatin(value: string): boolean {
  return /^[\x20-\x7E -ÿ]*$/.test(value);
}

const INK = rgb(14 / 255, 23 / 255, 38 / 255);
const MUTED = rgb(91 / 255, 100 / 255, 117 / 255);
const LINE = rgb(214 / 255, 209 / 255, 198 / 255);
const PRIMARY = rgb(15 / 255, 95 / 255, 92 / 255);
const ACCENT_SOFT = rgb(252 / 255, 243 / 255, 220 / 255);
const ACCENT_INK = rgb(122 / 255, 79 / 255, 0);

function wrap(text: string, font: PDFFont, size: number, width: number): string[] {
  const lines: string[] = [];
  let current = "";
  for (const word of text.split(/\s+/)) {
    const next = current ? `${current} ${word}` : word;
    if (font.widthOfTextAtSize(next, size) > width && current) {
      lines.push(current);
      current = word;
    } else {
      current = next;
    }
  }
  if (current) lines.push(current);
  return lines;
}

function drawWatermark(page: PDFPage, font: PDFFont): void {
  const { width, height } = page.getSize();
  page.drawText("SPECIMEN", {
    x: width / 2 - 230,
    y: height / 2 - 120,
    size: 110,
    font,
    color: rgb(0.85, 0.83, 0.79),
    opacity: 0.45,
    rotate: degrees(35),
  });
}

export async function buildPrefillPdf(input: PrefillInput): Promise<PrefillResult> {
  const pdf = await PDFDocument.create();
  pdf.setTitle(`SPECIMEN practice form - ${input.serviceTitle} (EnigmaDoc demo)`);
  pdf.setSubject("Demo practice copy. Not a government form.");
  pdf.setProducer("EnigmaDoc demo (pdf-lib)");
  pdf.setCreator("EnigmaDoc demo");

  const page = pdf.addPage([595.28, 841.89]); // A4 in points
  const regular = await pdf.embedFont(StandardFonts.Helvetica);
  const bold = await pdf.embedFont(StandardFonts.HelveticaBold);
  const { width, height } = page.getSize();
  const margin = 48;
  const contentWidth = width - margin * 2;

  drawWatermark(page, bold);

  // Banner: demo, not a government form.
  const bannerHeight = 54;
  let y = height - margin - bannerHeight;
  page.drawRectangle({ x: margin, y, width: contentWidth, height: bannerHeight, color: ACCENT_SOFT, borderColor: ACCENT_INK, borderWidth: 1 });
  page.drawText("SPECIMEN - PRACTICE COPY - NOT A GOVERNMENT FORM", { x: margin + 14, y: y + 32, size: 12, font: bold, color: ACCENT_INK });
  page.drawText("Demo / sandbox. Nothing has been submitted. No money is charged.", { x: margin + 14, y: y + 14, size: 10, font: regular, color: ACCENT_INK });

  y -= 44;
  page.drawText(input.serviceTitle, { x: margin, y, size: 22, font: bold, color: INK });
  y -= 20;
  page.drawText(`Your details, prepared on ${input.preparedOn}`, { x: margin, y, size: 11, font: regular, color: MUTED });
  y -= 28;

  const handwritten: string[] = [];
  const rowHeight = 46;
  for (const field of input.fields) {
    const printable = field.value.trim() !== "" && isPrintableLatin(field.value);
    if (field.value.trim() !== "" && !printable) handwritten.push(field.label);
    const label = isPrintableLatin(field.label) ? field.label : "Field";
    page.drawText(label.toUpperCase(), { x: margin, y, size: 8.5, font: bold, color: MUTED });
    page.drawRectangle({ x: margin, y: y - rowHeight + 14, width: contentWidth, height: rowHeight - 20, borderColor: LINE, borderWidth: 1 });
    const value = printable ? field.value.trim() : field.value.trim() === "" ? "" : HANDWRITE_NOTE;
    const [firstLine = ""] = wrap(value, regular, 13, contentWidth - 20);
    page.drawText(firstLine, { x: margin + 10, y: y - rowHeight + 23, size: 13, font: regular, color: printable ? INK : MUTED });
    y -= rowHeight + 8;
  }

  // Next steps.
  y -= 6;
  page.drawText("What to do next", { x: margin, y, size: 13, font: bold, color: PRIMARY });
  y -= 18;
  const steps = [
    "1. Check every detail against your original documents.",
    "2. Copy the details onto the official form from the office or the official website.",
    "3. Submit the official form yourself, with the documents on your checklist.",
  ];
  for (const step of steps) {
    page.drawText(step, { x: margin, y, size: 11, font: regular, color: INK });
    y -= 16;
  }

  const footer = wrap(
    "Prepared with EnigmaDoc, an SSIP 2.0 proof of concept at KPGU. This page is not a government document and is not valid as an application. EnigmaDoc does not submit forms to any office.",
    regular,
    9,
    contentWidth,
  );
  footer.forEach((line, index) => {
    page.drawText(line, { x: margin, y: margin + (footer.length - 1 - index) * 12, size: 9, font: regular, color: MUTED });
  });

  return { bytes: await pdf.save(), handwritten };
}
