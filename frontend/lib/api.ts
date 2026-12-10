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

export type ImageQualityIssue = "blurry" | "too_dark" | "too_bright";

export interface ImageQualityResponse {
  ok: boolean;
  blur_score: number;
  brightness: number;
  issues: ImageQualityIssue[];
}

/** Is the photo sharp and bright enough to read? (OpenCV on the backend; nothing is stored.) */
export async function checkImageQuality(file: Blob): Promise<ImageQualityResponse> {
  const formData = new FormData();
  formData.append("file", file, "photo.jpg");
  return request<ImageQualityResponse>("/api/image/quality", { method: "POST", body: formData });
}

export interface TextToSpeechResponse {
  audio_base64: string;
  mime_type: string;
  provider: string;
}

/** Sarvam text-to-speech (full profile + sarvam_voice). 503 "use_browser_speech" means: use the browser. */
export async function textToSpeech(text: string, language: string): Promise<TextToSpeechResponse> {
  return request<TextToSpeechResponse>("/api/speech/tts", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ text: text.slice(0, 2500), language }),
  });
}

/** The SPECIMEN demo card bundled with the app (public/demo/), as a File for the real reading flow. */
export async function loadSampleDocument(): Promise<File> {
  const response = await fetch("/demo/specimen-card.png");
  if (!response.ok) {
    throw new ApiError(response.status, "The sample document could not be loaded.");
  }
  const blob = await response.blob();
  return new File([blob], "specimen-card.png", { type: "image/png" });
}

export interface FeedbackRequest {
  helpful: boolean;
  language: "en" | "hi" | "gu";
  provider: string;
  found: boolean;
  /** Ids of the cited knowledge-base files. Never the question or answer text. */
  source_ids: string[];
}

export interface FeedbackSummary {
  total: number;
  helpful: number;
  not_helpful: number;
  by_language: Record<string, { helpful: number; not_helpful: number }>;
}

/** "Was this useful?" on an answer (feature `feedback`). Stores no personal data. */
export async function sendFeedback(feedback: FeedbackRequest): Promise<void> {
  await request<{ ok: boolean }>("/api/feedback", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(feedback),
  });
}

export async function getFeedbackSummary(signal?: AbortSignal): Promise<FeedbackSummary> {
  return request<FeedbackSummary>("/api/feedback/summary", { method: "GET", signal });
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
