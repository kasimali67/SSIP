// Run: node --experimental-strip-types --test frontend/tests/tracker.test.mjs
import assert from "node:assert/strict";
import { test } from "node:test";

import { addApplication, currentStep, newApplication, removeApplication, setStep } from "../lib/tracker.ts";

const day1 = new Date("2026-12-10T10:00:00Z");
const day2 = new Date("2026-12-12T10:00:00Z");

test("a new application starts with only 'prepared' done", () => {
  const item = newApplication("DEMO-1234", "ration-card", day1);
  assert.equal(item.steps.prepared, day1.toISOString());
  assert.equal(currentStep(item), "documents");
});

test("the same reference is added once, newest first", () => {
  let list = addApplication([], newApplication("DEMO-1", "pan-apply", day1));
  list = addApplication(list, newApplication("DEMO-2", "voter-id", day2));
  list = addApplication(list, newApplication("DEMO-1", "pan-apply", day2));
  assert.deepEqual(list.map((item) => item.ref), ["DEMO-2", "DEMO-1"]);
});

test("marking a later step fills earlier ones; unmarking clears later ones", () => {
  let list = [newApplication("DEMO-1", "ration-card", day1)];
  list = setStep(list, "DEMO-1", "submitted", true, day2);
  assert.equal(list[0].steps.documents, day2.toISOString());
  assert.equal(list[0].steps.submitted, day2.toISOString());
  assert.equal(currentStep(list[0]), "acknowledged");
  list = setStep(list, "DEMO-1", "documents", false, day2);
  assert.equal(list[0].steps.documents, null);
  assert.equal(list[0].steps.submitted, null);
  assert.equal(list[0].steps.prepared, day1.toISOString());
});

test("'prepared' cannot be unmarked and entries can be removed", () => {
  let list = [newApplication("DEMO-1", "ration-card", day1)];
  list = setStep(list, "DEMO-1", "prepared", false, day2);
  assert.equal(list[0].steps.prepared, day1.toISOString());
  assert.deepEqual(removeApplication(list, "DEMO-1"), []);
});
