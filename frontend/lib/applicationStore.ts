export interface ApplicationState {
  serviceId: string;
  fields: Record<string, string>;
  step: number;
  paymentStatus: "pending" | "paid";
  workerStatus: string;
  refId: string | null;
}

const KEY = "enigmadoc.application";

const EMPTY: ApplicationState = {
  serviceId: "",
  fields: {},
  step: 1,
  paymentStatus: "pending",
  workerStatus: "idle",
  refId: null,
};

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null;
}

export function getApplication(): ApplicationState {
  if (typeof window === "undefined") {
    return { ...EMPTY };
  }
  try {
    const raw = window.sessionStorage.getItem(KEY);
    if (!raw) {
      return { ...EMPTY };
    }
    const parsed: unknown = JSON.parse(raw);
    if (!isRecord(parsed)) {
      return { ...EMPTY };
    }
    return {
      serviceId: typeof parsed.serviceId === "string" ? parsed.serviceId : "",
      fields:
        isRecord(parsed.fields)
          ? Object.fromEntries(
              Object.entries(parsed.fields).map(([key, value]) => [
                key,
                typeof value === "string" ? value : "",
              ]),
            )
          : {},
      step: typeof parsed.step === "number" ? parsed.step : 1,
      paymentStatus: parsed.paymentStatus === "paid" ? "paid" : "pending",
      workerStatus:
        typeof parsed.workerStatus === "string" ? parsed.workerStatus : "idle",
      refId: typeof parsed.refId === "string" ? parsed.refId : null,
    };
  } catch {
    return { ...EMPTY };
  }
}

export function saveApplication(state: ApplicationState): void {
  window.sessionStorage.setItem(KEY, JSON.stringify(state));
}

export function clearApplication(): void {
  window.sessionStorage.removeItem(KEY);
}
