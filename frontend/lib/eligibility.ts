/**
 * Eligibility helper rules (round 2, feature `eligibility`). Plain typed data and one pure
 * function: no LLM, no network. Every rule is written from the procedure notes the assistant
 * answers from (backend/data/checklists/*.md); `source` names that file and the official
 * site it cites. The result is a guide, never an official decision.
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
export type MatchKind = "apply" | "update" | "renew";

/** Reason keys; their text lives in the dictionaries under `elig.reason.<key>`. */
export type ReasonKey =
  | "voterAdult"
  | "voterUnder18"
  | "panMissing"
  | "aadhaarMoved"
  | "rationNew"
  | "rationRenew"
  | "rationOutsideGujarat"
  | "rationNotNeeded";

export interface ServiceSource {
  /** Procedure note in backend/data/checklists/. */
  file: string;
  /** Official site named in that note's front matter. */
  url: string;
}

export const ELIGIBILITY_SOURCES: Record<ServiceId, ServiceSource> = {
  "voter-id": { file: "checklists/voter-id.md", url: "https://voters.eci.gov.in/" },
  "pan-apply": { file: "checklists/pan-apply.md", url: "https://www.incometax.gov.in/" },
  "aadhaar-update": { file: "checklists/aadhaar-update.md", url: "https://uidai.gov.in/" },
  "ration-card": { file: "checklists/ration-card.md", url: "https://www.digitalgujarat.gov.in/" },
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
 * Rules (each line cites its source note):
 * - voter-id.md: proof of age "18+" is required, so under 18 is "not yet".
 * - pan-apply.md: anyone without a PAN card can apply (the note sets no age limit).
 * - aadhaar-update.md: the update needs a new proof of address, so it matches people who
 *   have Aadhaar and moved house.
 * - ration-card.md / ration-card-renewal.md (Gujarat, digitalgujarat.gov.in): a new card for
 *   households in Gujarat that want subsidised food grain and have no card; renewal for
 *   households that already have one.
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
    matches.push({ serviceId: "pan-apply", kind: "apply", reason: "panMissing" });
  }

  if (has.has("aadhaar") && answers.moved === "yes") {
    matches.push({ serviceId: "aadhaar-update", kind: "update", reason: "aadhaarMoved" });
  }

  if (answers.gujarat === "no") {
    notNow.push({ serviceId: "ration-card", reason: "rationOutsideGujarat" });
  } else if (answers.gujarat === "yes") {
    if (has.has("ration")) {
      matches.push({ serviceId: "ration-card", kind: "renew", reason: "rationRenew" });
    } else if (answers.foodGrain === "yes") {
      matches.push({ serviceId: "ration-card", kind: "apply", reason: "rationNew" });
    } else if (answers.foodGrain === "no") {
      notNow.push({ serviceId: "ration-card", reason: "rationNotNeeded" });
    }
  }

  return { matches, notNow };
}
