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
  /** Service page the question was asked on (answer-cache key on the backend). */
  service_id?: string;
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
  /** True when the backend reused the same answer from the last 10 minutes. */
  cached?: boolean;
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
  serviceId?: string,
): Promise<RagQueryResponse> {
  const body: RagQueryRequest = { question };
  if (language) {
    body.language = language;
  }
  if (serviceId) {
    body.service_id = serviceId;
  }

  return request<RagQueryResponse>("/api/rag/query", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
}

/** The stream could not be opened (feature off, old backend, proxy): use /api/rag/query instead. */
class StreamUnavailable extends Error {}

function parseSseBlock(block: string): { event: string; data: string } | null {
  let event = "message";
  const data: string[] = [];
  for (const line of block.split("\n")) {
    if (line.startsWith("event:")) event = line.slice(6).trim();
    else if (line.startsWith("data:")) data.push(line.slice(5).replace(/^ /, ""));
  }
  return data.length > 0 ? { event, data: data.join("\n") } : null;
}

/**
 * POST /api/rag/stream (feature `streaming`): calls onDelta with the text so far, resolves
 * with the final answer. Throws StreamUnavailable when the stream cannot be opened.
 */
async function streamRag(question: string, language: string, onDelta: (textSoFar: string) => void): Promise<RagQueryResponse> {
  const token = await getAuthToken();
  let response: Response;
  try {
    response = await fetch(`${API_BASE_URL}/api/rag/stream`, {
      method: "POST",
      headers: { "Content-Type": "application/json", Accept: "text/event-stream", Authorization: `Bearer ${token}` },
      body: JSON.stringify({ question, language }),
    });
  } catch {
    throw new StreamUnavailable("network");
  }
  if (!response.ok || !response.body || !(response.headers.get("content-type") ?? "").includes("text/event-stream")) {
    throw new StreamUnavailable(`status ${response.status}`);
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  let text = "";
  for (;;) {
    const { value, done } = await reader.read();
    buffer += decoder.decode(value ?? new Uint8Array(), { stream: !done });
    let boundary = buffer.indexOf("\n\n");
    while (boundary !== -1) {
      const parsed = parseSseBlock(buffer.slice(0, boundary));
      buffer = buffer.slice(boundary + 2);
      boundary = buffer.indexOf("\n\n");
      if (!parsed) continue;
      const payload: unknown = JSON.parse(parsed.data);
      if (parsed.event === "delta") {
        text += (payload as { text?: string }).text ?? "";
        onDelta(text);
      } else if (parsed.event === "done") {
        return payload as RagQueryResponse;
      } else if (parsed.event === "error") {
        const body = payload as Partial<ApiErrorBody>;
        throw new ApiError(body.code ?? 503, body.message ?? "The answer service failed.", body.details);
      }
    }
    if (done) break;
  }
  throw new ApiError(503, "The answer stopped part way. Please ask again.");
}

/**
 * One question, in the chosen language. With `streaming` on, the answer appears piece by
 * piece (onDelta); if the stream cannot be opened it falls back to /api/rag/query, which
 * keeps the saved demo answers working.
 */
export async function askQuestion(
  question: string,
  language: string,
  options: { streaming: boolean; onDelta?: (textSoFar: string) => void },
): Promise<RagQueryResponse> {
  if (options.streaming) {
    try {
      return await streamRag(question, language, options.onDelta ?? (() => {}));
    } catch (error) {
      if (!(error instanceof StreamUnavailable)) throw error;
    }
  }
  return queryRag(question, language);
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

export interface RetrievalScore {
  language: string;
  n: number;
  hit_at_1: number | null;
  hit_at_5: number | null;
  mrr: number | null;
  correct_refusal: number | null;
  latency_ms_median: number | null;
}

export interface AnswerScore {
  language: string;
  n_sent: number;
  answered: number | null;
  key_fact_match: number | null;
  correct_refusal: number | null;
  latency_ms_median: number | null;
  latency_ms_p90: number | null;
}

export interface RagEvaluation {
  date: string;
  run_at: string;
  commit: string;
  n_questions: number;
  n_answerable: number;
  n_unanswerable: number;
  n_per_language: Record<string, number>;
  index_chunks: number | null;
  dense: RetrievalScore[];
  blended: RetrievalScore[];
  answers: AnswerScore[];
  answer_providers: Record<string, number>;
}

export interface OcrScore {
  slice: string;
  cards: number;
  name: number | null;
  dob: number | null;
  gender: number | null;
  id_last4: number | null;
  all_fields: number | null;
  wrong_not_flagged: number;
  wrong_values: number;
}

export interface OcrEvaluation {
  date: string;
  run_at: string;
  commit: string;
  n_cards: number;
  provider: string;
  scores: OcrScore[];
  tesseract_installed_langs: string[];
}

export interface SystemSummary {
  profile: string;
  preset: string;
  llm: string;
  llm_chain: string[];
  retrieval: string;
  ocr: string[];
  translation: string;
  speech: string;
  embeddings_model: string;
  index_size: number | null;
}

export interface ImpactResponse {
  rag: RagEvaluation | null;
  ocr: OcrEvaluation | null;
  system: SystemSummary;
}

/** Latest dated evaluation results and system status (feature `impact`). */
export async function getImpact(signal?: AbortSignal): Promise<ImpactResponse> {
  return request<ImpactResponse>("/api/impact", { method: "GET", signal });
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
