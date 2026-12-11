/**
 * Eligibility helper rules (round 2, feature `eligibility`). Plain typed data and one pure
 * function: no LLM, no network. Every rule is written from an official page in the knowledge
 * base the assistant answers from (backend/data/kb/); `ELIGIBILITY_SOURCES` links that page.
 * The result is a guide, never an official decision.
 *
 * This file has no runtime imports so `node --experimental-strip-types --test` can load it
 * (frontend/tests/eligibility.test.mjs).
 */
import type { ServiceId } from "./services";

export type AgeGroup = "under18" | "18to59" | "60plus";
export type HeldDocument = "aadhaar" | "pan" | "voter" | "ration";
export type YesNo = "yes" | "no";

export interface EligibilityAnswers {
  age: AgeGroup | null;
  gujarat: YesNo | null;
  /** Documents the person already has; an empty list means "none of these". */
  has: HeldDocument[] | null;
  moved: YesNo | null;
  foodGrain: YesNo | null;
}

export type QuestionId = keyof EligibilityAnswers;

export const QUESTION_ORDER: readonly QuestionId[] = ["age", "gujarat", "has", "moved", "foodGrain"];

export const AGE_OPTIONS: readonly AgeGroup[] = ["under18", "18to59", "60plus"];
export const HELD_OPTIONS: readonly HeldDocument[] = ["aadhaar", "pan", "voter", "ration"];
export const YES_NO_OPTIONS: readonly YesNo[] = ["yes", "no"];

export const EMPTY_ANSWERS: EligibilityAnswers = { age: null, gujarat: null, has: null, moved: null, foodGrain: null };

/** What the person can do for a service. */
export type MatchKind = "apply" | "update";

/** Reason keys; their text lives in the dictionaries under `elig.reason.<key>`. */
export type ReasonKey =
  | "voterAdult"
  | "voterUnder18"
  | "panMissing"
  | "panMinor"
  | "panNeedsAadhaar"
  | "aadhaarMoved"
  | "rationNew"
  | "rationHave"
  | "rationOutsideGujarat"
  | "rationNotNeeded";

export interface ServiceSource {
  /** Title of the official page the rule comes from. */
  title: string;
  /** The page itself (also in backend/data/kb/<service>/). */
  url: string;
}

export const ELIGIBILITY_SOURCES: Record<ServiceId, ServiceSource> = {
  "voter-id": { title: "Electoral roll FAQ (ECI)", url: "https://www.eci.gov.in/Documents/Final-ER-FAQ.pdf" },
  "pan-apply": {
    title: "Instant e-PAN (Income Tax e-Filing help)",
    url: "https://www.incometax.gov.in/iec/foportal/help/all-topics/e-filing-services/instant-e-pan",
  },
  "aadhaar-update": { title: "Updating Data on Aadhaar (UIDAI)", url: "https://uidai.gov.in/en/updating-data-on-aadhaar" },
  "ration-card": { title: "નવું રેશન કાર્ડ મેળવવા બાબત (Collectorate Ahmedabad)", url: "https://ahmedabad.gujarat.gov.in/new-ration-card" },
};

export interface EligibilityMatch {
  serviceId: ServiceId;
  kind: MatchKind;
  reason: ReasonKey;
}

export interface EligibilityNotNow {
  serviceId: ServiceId;
  reason: ReasonKey;
}

export interface EligibilityResult {
  matches: EligibilityMatch[];
  notNow: EligibilityNotNow[];
}

export function isComplete(answers: EligibilityAnswers): boolean {
  return QUESTION_ORDER.every((id) => answers[id] !== null);
}

/**
 * Rules (each line cites its official page):
 * - ECI electoral-roll FAQ: a citizen who has completed 18 years on a qualifying date can be
 *   enrolled, so under 18 is "not yet".
 * - Instant e-PAN help: for an individual who has no PAN; a minor is not eligible; a valid
 *   Aadhaar number with a linked mobile number is a prerequisite.
 * - UIDAI "Updating Data on Aadhaar": the address can change after moving (migration), so the
 *   update matches people who have Aadhaar and moved house.
 * - Ahmedabad Collectorate "new ration card" (Gujarat): a new card for households in Gujarat
 *   that want ration and have no card. No official renewal or change page is in the knowledge
 *   base, so a household that already has a card is only told to ask the Mamlatdar office.
 */
export function evaluateEligibility(answers: EligibilityAnswers): EligibilityResult {
  const has = new Set<HeldDocument>(answers.has ?? []);
  const matches: EligibilityMatch[] = [];
  const notNow: EligibilityNotNow[] = [];

  if (answers.age === "under18") {
    notNow.push({ serviceId: "voter-id", reason: "voterUnder18" });
  } else if (answers.age !== null && !has.has("voter")) {
    matches.push({ serviceId: "voter-id", kind: "apply", reason: "voterAdult" });
  }

  if (answers.has !== null && !has.has("pan")) {
    if (answers.age === "under18") {
      notNow.push({ serviceId: "pan-apply", reason: "panMinor" });
    } else if (!has.has("aadhaar")) {
      notNow.push({ serviceId: "pan-apply", reason: "panNeedsAadhaar" });
    } else if (answers.age !== null) {
      matches.push({ serviceId: "pan-apply", kind: "apply", reason: "panMissing" });
    }
  }

  if (has.has("aadhaar") && answers.moved === "yes") {
    matches.push({ serviceId: "aadhaar-update", kind: "update", reason: "aadhaarMoved" });
  }

  if (answers.gujarat === "no") {
    notNow.push({ serviceId: "ration-card", reason: "rationOutsideGujarat" });
  } else if (answers.gujarat === "yes") {
    if (has.has("ration")) {
      notNow.push({ serviceId: "ration-card", reason: "rationHave" });
    } else if (answers.foodGrain === "yes") {
      matches.push({ serviceId: "ration-card", kind: "apply", reason: "rationNew" });
    } else if (answers.foodGrain === "no") {
      notNow.push({ serviceId: "ration-card", reason: "rationNotNeeded" });
    }
  }

  return { matches, notNow };
}
