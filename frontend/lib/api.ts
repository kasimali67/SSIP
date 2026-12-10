import { getSupabaseClient } from "@/lib/supabaseClient";

export interface OcrField {
  value: string | null;
  confidence: number;
}

export interface OcrExtractResponse {
  name: OcrField;
  dob: OcrField;
  id_number: OcrField;
  gender?: OcrField;
  ocr_provider?: string;
  extraction_method?: "llm" | "rules";
  is_demo?: boolean;
  audit_logged?: boolean;
}

export interface RagQueryRequest {
  question: string;
  language?: string;
}

export interface SourceRef {
  id: string;
  title: string;
  url: string;
}

/** Which provider answered. "saved_demo" = replayed saved demo result; "none" = no official text matched. */
export type AnswerProvider =
  | "gemini"
  | "groq"
  | "openai_compatible"
  | "saved_demo"
  | "none"
  | "unknown";

export interface RagQueryResponse {
  answer: string;
  sources: string[];
  language?: "en" | "hi" | "gu";
  translation_status?: "success" | "skipped" | "failed";
  provider?: AnswerProvider;
  fallback_used?: boolean;
  found?: boolean;
  source_details?: SourceRef[];
}

interface ApiErrorBody {
  code: number;
  message: string;
  details?: Record<string, unknown>;
}

const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";

export class ApiError extends Error {
  readonly status: number;
  readonly details: Record<string, unknown> | undefined;

  constructor(
    status: number,
    message: string,
    details?: Record<string, unknown>,
  ) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.details = details;
  }
}

async function getAuthToken(): Promise<string> {
  const client = getSupabaseClient();
  if (!client) {
    return "mock_demo_token_12345";
  }

  try {
    const { data } = await client.auth.getSession();
    const token = data.session?.access_token;
    if (token) {
      return token;
    }
  } catch {
    // fall through to the demo token
  }

  return "mock_demo_token_12345";
}

async function request<T>(path: string, init: RequestInit): Promise<T> {
  const token = await getAuthToken();
  const headers = new Headers(init.headers);
  headers.set("Authorization", `Bearer ${token}`);

  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...init,
    headers,
  });

  const payload: unknown = await response.json().catch(() => null);

  if (!response.ok) {
    const body = payload as Partial<ApiErrorBody> | null;
    throw new ApiError(
      response.status,
      body?.message ?? "The request failed.",
      body?.details,
    );
  }

  return payload as T;
}

export type AppProfile = "demo" | "full";
export type FeaturePreset = "round1" | "round2";

export interface PublicConfig {
  profile: AppProfile;
  preset: FeaturePreset;
  features: Record<string, boolean>;
}

/** Profile, preset and feature flags from the backend (the source of truth). */
export async function getPublicConfig(signal?: AbortSignal): Promise<PublicConfig> {
  const response = await fetch(`${API_BASE_URL}/api/config`, { signal });
  if (!response.ok) {
    throw new ApiError(response.status, "Could not load the app configuration.");
  }
  return (await response.json()) as PublicConfig;
}

export async function extractOcr(file: File): Promise<OcrExtractResponse> {
  const formData = new FormData();
  formData.append("file", file);

  return request<OcrExtractResponse>("/api/ocr/extract", {
    method: "POST",
    body: formData,
  });
}

export async function queryRag(
  question: string,
  language?: string,
): Promise<RagQueryResponse> {
  const body: RagQueryRequest = { question };
  if (language) {
    body.language = language;
  }

  return request<RagQueryResponse>("/api/rag/query", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
}

export interface DemoPortalPayload {
  fullName: string;
  dob: string;
  address: string;
}

export interface SubmissionResponse {
  success: boolean;
  status: string;
  detail?: string | null;
  final_url?: string | null;
  urn?: string | null;
  screenshot_b64?: string | null;
  error?: string | null;
}

export async function submitToDemoPortal(
  payload: DemoPortalPayload,
): Promise<SubmissionResponse> {
  return request<SubmissionResponse>("/api/v1/submission/execute", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      citizen: {
        name: payload.fullName,
        dob: payload.dob,
        address: payload.address,
      },
    }),
  });
}
