// Run: node --experimental-strip-types --test frontend/tests/prefill.test.mjs
import assert from "node:assert/strict";
import { test } from "node:test";

import { PDFDocument } from "pdf-lib";

import { buildPrefillPdf, isPrintableLatin } from "../lib/prefill.ts";

test("builds a one-page SPECIMEN PDF with a demo title", async () => {
  const result = await buildPrefillPdf({
    serviceTitle: "Ration card",
    preparedOn: "10 December 2026",
    fields: [
      { label: "Head of family name", value: "Specimen Kumar Patel" },
      { label: "Number of family members", value: "4" },
      { label: "Address", value: "" },
    ],
  });
  assert.equal(new TextDecoder().decode(result.bytes.slice(0, 5)), "%PDF-");
  const pdf = await PDFDocument.load(result.bytes);
  assert.equal(pdf.getPageCount(), 1);
  assert.match(pdf.getTitle() ?? "", /SPECIMEN practice form - Ration card/);
  assert.deepEqual(result.handwritten, []);
});

test("Gujarati and Hindi values are left for handwriting instead of printing broken letters", async () => {
  const result = await buildPrefillPdf({
    serviceTitle: "Voter ID",
    preparedOn: "10 December 2026",
    fields: [
      { label: "Full name", value: "સ્પેસિમેન પટેલ" },
      { label: "Relative's name", value: "स्पेसिमेन" },
      { label: "Date of birth", value: "15/08/1990" },
    ],
  });
  assert.deepEqual(result.handwritten, ["Full name", "Relative's name"]);
});

test("isPrintableLatin", () => {
  assert.equal(isPrintableLatin("Specimen Kumar Patel, 15/08/1990"), true);
  assert.equal(isPrintableLatin("પટેલ"), false);
});
