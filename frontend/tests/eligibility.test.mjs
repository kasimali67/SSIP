// Run: node --experimental-strip-types --test frontend/tests/eligibility.test.mjs
// Pure rule tests for lib/eligibility.ts (no browser, no network).
import assert from "node:assert/strict";
import { test } from "node:test";

import { EMPTY_ANSWERS, evaluateEligibility, isComplete } from "../lib/eligibility.ts";

const ids = (list) => list.map((item) => `${item.serviceId}:${item.reason}`).sort();

test("adult in Gujarat with no documents matches voter ID, PAN and a new ration card", () => {
  const result = evaluateEligibility({ age: "18to59", gujarat: "yes", has: [], moved: "no", foodGrain: "yes" });
  assert.deepEqual(ids(result.matches), ["pan-apply:panMissing", "ration-card:rationNew", "voter-id:voterAdult"]);
  assert.deepEqual(result.notNow, []);
});

test("under 18 is told voter ID is not yet possible", () => {
  const result = evaluateEligibility({ age: "under18", gujarat: "yes", has: ["aadhaar"], moved: "no", foodGrain: "no" });
  assert.ok(result.notNow.some((item) => item.serviceId === "voter-id" && item.reason === "voterUnder18"));
  assert.ok(!result.matches.some((item) => item.serviceId === "voter-id"));
});

test("Aadhaar holder who moved house gets the Aadhaar address update", () => {
  const result = evaluateEligibility({ age: "60plus", gujarat: "yes", has: ["aadhaar", "pan", "voter"], moved: "yes", foodGrain: "no" });
  assert.deepEqual(ids(result.matches), ["aadhaar-update:aadhaarMoved"]);
  assert.deepEqual(ids(result.notNow), ["ration-card:rationNotNeeded"]);
});

test("existing ration card means renewal, not a new card", () => {
  const result = evaluateEligibility({ age: "18to59", gujarat: "yes", has: ["ration", "pan", "voter"], moved: "no", foodGrain: "yes" });
  assert.deepEqual(result.matches, [{ serviceId: "ration-card", kind: "renew", reason: "rationRenew" }]);
});

test("outside Gujarat the ration card is not covered", () => {
  const result = evaluateEligibility({ age: "18to59", gujarat: "no", has: ["pan", "voter"], moved: "no", foodGrain: "yes" });
  assert.deepEqual(result.matches, []);
  assert.deepEqual(ids(result.notNow), ["ration-card:rationOutsideGujarat"]);
});

test("isComplete needs every answer", () => {
  assert.equal(isComplete(EMPTY_ANSWERS), false);
  assert.equal(isComplete({ age: "18to59", gujarat: "yes", has: [], moved: "no", foodGrain: "no" }), true);
});
