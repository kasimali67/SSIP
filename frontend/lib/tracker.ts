/**
 * Application tracker (round 2, feature `tracker`). Kept on this device only (localStorage),
 * labelled demo. EnigmaDoc cannot see an office's real status, so after "prepared" every step
 * is ticked by the citizen; nothing is fetched from any government system.
 *
 * Pure list helpers plus two storage functions; no runtime imports, so the node test runner
 * can load it (frontend/tests/tracker.test.mjs).
 */
export const TRACKER_STEPS = ["prepared", "documents", "submitted", "acknowledged", "decision"] as const;
export type TrackerStep = (typeof TRACKER_STEPS)[number];

export interface TrackedApplication {
  /** Demo reference number from the demo acknowledgement. */
  ref: string;
  serviceId: string;
  createdAt: string;
  /** ISO date each step was marked done, or null. */
  steps: Record<TrackerStep, string | null>;
}

export const TRACKER_KEY = "enigmadoc.tracker";
const MAX_ENTRIES = 20;

export function newApplication(ref: string, serviceId: string, now: Date): TrackedApplication {
  const steps = Object.fromEntries(TRACKER_STEPS.map((step) => [step, null])) as Record<TrackerStep, string | null>;
  steps.prepared = now.toISOString();
  return { ref, serviceId, createdAt: now.toISOString(), steps };
}

/** Adds the application once (by reference); newest first; keeps at most 20. */
export function addApplication(list: TrackedApplication[], entry: TrackedApplication): TrackedApplication[] {
  if (list.some((item) => item.ref === entry.ref)) return list;
  return [entry, ...list].slice(0, MAX_ENTRIES);
}

/** Marks a step done (or not done). Later steps cannot be done before earlier ones. */
export function setStep(
  list: TrackedApplication[],
  ref: string,
  step: TrackerStep,
  done: boolean,
  now: Date,
): TrackedApplication[] {
  const index = TRACKER_STEPS.indexOf(step);
  return list.map((item) => {
    if (item.ref !== ref || step === "prepared") return item;
    const steps = { ...item.steps };
    if (done) {
      TRACKER_STEPS.slice(1, index + 1).forEach((earlier) => {
        steps[earlier] = steps[earlier] ?? now.toISOString();
      });
    } else {
      TRACKER_STEPS.slice(index).forEach((later) => {
        steps[later] = null;
      });
    }
    return { ...item, steps };
  });
}

export function removeApplication(list: TrackedApplication[], ref: string): TrackedApplication[] {
  return list.filter((item) => item.ref !== ref);
}

/** The first step not yet done, or null when every step is done. */
export function currentStep(item: TrackedApplication): TrackerStep | null {
  return TRACKER_STEPS.find((step) => item.steps[step] === null) ?? null;
}

function isTracked(value: unknown): value is TrackedApplication {
  if (typeof value !== "object" || value === null) return false;
  const record = value as Record<string, unknown>;
  if (typeof record.ref !== "string" || typeof record.serviceId !== "string" || typeof record.createdAt !== "string") return false;
  if (typeof record.steps !== "object" || record.steps === null) return false;
  const steps = record.steps as Record<string, unknown>;
  return TRACKER_STEPS.every((step) => steps[step] === null || typeof steps[step] === "string");
}

export function loadTracker(): TrackedApplication[] {
  if (typeof window === "undefined") return [];
  try {
    const parsed: unknown = JSON.parse(window.localStorage.getItem(TRACKER_KEY) ?? "[]");
    return Array.isArray(parsed) ? parsed.filter(isTracked) : [];
  } catch {
    return [];
  }
}

export function saveTracker(list: TrackedApplication[]): void {
  try {
    window.localStorage.setItem(TRACKER_KEY, JSON.stringify(list));
  } catch {
    /* storage full or blocked: the tracker just is not remembered */
  }
}
