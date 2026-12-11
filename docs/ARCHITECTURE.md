# EnigmaDoc architecture

EnigmaDoc has two **profiles** that share all application code. One setting switches between them:

- `APP_PROFILE=demo` is round 1. It runs on a laptop and needs no database server.
- `APP_PROFILE=full` is round 2. It uses Supabase and Sarvam.

`FEATURE_PRESET=round1|round2` decides which citizen features are visible. A `FEATURE_<NAME>=true|false` line overrides a single feature.

Each part sits behind a small interface, and a factory picks the implementation from the settings (`backend/app/core/config.py`). Every answer reports `provider` (who answered) and `fallback_used`. `GET /health` lists the active implementation of every part, and never shows key values.

## Overview

```mermaid
flowchart LR
  subgraph Browser["Citizen's phone / laptop (Next.js)"]
    UI[Premium civic UI<br/>EN / HI / GU]
    BS[Browser speech<br/>SpeechRecognition / speechSynthesis]
  end

  UI -->|/api/ocr/extract| OCR
  UI -->|/api/rag/query| RAG
  UI -->|/api/verify| VER
  UI -->|/api/speech/*| SPEECH
  UI -->|/api/config, /health| CFG

  subgraph API["FastAPI backend"]
    CFG[Settings + feature flags]
    OCR[OCR chain] --> STRUCT[Structuring<br/>mask ID to last 4]
    RAG[RAG engine] --> EMB[Multilingual embeddings<br/>MiniLM-L12 384-d]
    RAG --> RET{{Retriever}}
    RAG --> LLM{{LLM chain}}
    RAG --> LANG{{Language strategy}}
    RAG --> CACHE[(Saved demo outputs)]
    VER[Verification<br/>RapidFuzz] --> DL[DigiLocker sandbox]
    SPEECH{{Speech}}
    DB{{Database}}
    AUTH{{Auth}}
  end
```

## Profiles side by side

```mermaid
flowchart TB
  subgraph demo["APP_PROFILE=demo (round 1)"]
    d_db[(SQLite file<br/>backend/data/enigmadoc_demo.db)]
    d_ret[LocalVectorIndex<br/>numpy cosine, backend/data/index]
    d_llm[Gemini → Groq → saved demo output]
    d_lang[LLM-direct<br/>answer written in the user's language]
    d_sp[Browser speech]
    d_ocr[Gemini vision → Tesseract → SPECIMEN fixture]
    d_auth[Mock user]
  end
  subgraph full["APP_PROFILE=full (round 2)"]
    f_db[(Supabase Postgres<br/>asyncpg + Alembic)]
    f_ret[PgVectorRetriever<br/>HNSW cosine index]
    f_llm[Gemini → Groq → saved demo output]
    f_lang[Sarvam Mayura translation<br/>LLM-direct if it fails]
    f_sp[Sarvam speech-to-text / text-to-speech<br/>browser if it fails]
    f_ocr[Google Vision → Gemini vision → Tesseract → fixture]
    f_auth[Supabase Auth JWT<br/>JWKS or HS256]
  end
```

## What each adapter does

| Part | Interface / factory | demo | full |
|---|---|---|---|
| Database | `app/db.py` (`get_engine`, `init_demo_database`) | SQLite via `sqlite+aiosqlite`. Tables are created at startup; the pgvector table and Supabase's `auth.users` are skipped. | Postgres via `postgresql+asyncpg`. The schema comes from Alembic. Same models, because the column types are portable (`Uuid`, JSON with a JSONB variant). |
| Retrieval | `Retriever` (`app/services/retrieval/`), `get_retriever()` | `LocalVectorIndex`. It chunks `data/kb/**/*.md` (official pages; the old demo checklists were retired in Phase 7), embeds them, and saves `embeddings.npy` + `meta.json`. It rebuilds when the hash of the sources, model and chunker changes. Both retrievers feed the same blend step (`blend.py`): 25 dense candidates, a keyword bonus for the service named in the question (EN/HI/GU), then top 5. | `PgVectorRetriever`: cosine distance on `document_chunk.embedding` (HNSW). |
| Embeddings | `Embedder` (`app/services/embeddings.py`) | fastembed `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`: 384-d, about 50 languages including Hindi and Gujarati, L2-normalised. The model is cached in `data/models/`, so the demo works offline. | Same model. 384-d keeps the pgvector column. |
| LLM | `LLMProvider` + `LLMChain` (`app/services/llm/`) | `GeminiProvider` (google-genai), then `OpenAICompatibleProvider` (Groq). Each has a timeout and retries on 429/5xx/network errors. If all fail, the route replays a saved answer from `data/demo_cache/`. | Same chain. Any OpenAI-compatible endpoint (OpenRouter, xAI) can be swapped in with `LLM_PRIMARY/LLM_FALLBACK=openai_compatible`. |
| Language | `answer_in_language` (`app/services/i18n.py`) | LLM-direct. Multilingual retrieval means the question is never translated; the LLM writes the answer in the chosen language from the English context. | Sarvam Mayura translates the English answer. If Sarvam fails, the LLM is asked again in LLM-direct mode and the answer is marked `fallback_used`. |
| Speech | `SarvamSpeech` (`app/services/speech.py`), `/api/speech/stt`, `/api/speech/tts` | The endpoints answer 503 `use_browser_speech`, and the browser APIs are used. | Sarvam `saaras:v4` speech-to-text and `bulbul:v3` text-to-speech (needs `FEATURE_SARVAM_VOICE`). The browser is the fallback. |
| OCR | `OcrProvider` chain (`app/services/ocr/providers.py`) | `gemini_vision` → `tesseract` (only if installed with guj/hin data) → `demo_fixture` (SPECIMEN data, flagged `is_demo`). | `google_vision` → `gemini_vision` → `tesseract` → `demo_fixture`. |
| Structuring | `structure_document` | Regex finds the ID number and masks it to the last 4 digits. Gemini vision returns name, date of birth and gender together with the lines, and each value is checked against the line it came from: a value that is not in its cited line gets confidence 0. Other providers go through the LLM chain, with rules as the fallback. | Same. |
| Auth | `get_current_user` (`app/core/security.py`) | Mock citizen. | Supabase JWT: RS256/ES256 via the project's JWKS, HS256 via `SUPABASE_JWT_SECRET` for older projects. |
| Records check | DigiLocker client | Sandbox. | Sandbox (live access needs government partner registration). |

## Request flow: a question in Gujarati

1. `POST /api/rag/query {"question": "...", "language": "gu"}`.
2. The question is embedded as asked (multilingual model). No translation call is made.
3. The retriever returns the top 5 chunks, and chunks with cosine distance above `RAG_MAX_DISTANCE` (0.75) are dropped.
4. If nothing is left, the answer is the localized "I could not find this in the official rules" message, with `found=false` and `provider="none"`. The LLM is not called.
5. Otherwise the LLM chain answers only from the context: Gemini first, then Groq. The response carries `provider`, `fallback_used`, `sources` and `source_details` (title, official URL).
6. If every provider fails (or there is no internet), the route looks for a saved answer to the same question in the same language. That answer is returned as `provider="saved_demo"`, and the UI labels it "saved demo result".
7. The audit log stores only counts and the language, never the question or the answer.

## Privacy notes

- ID numbers are masked to the last 4 digits before anything is stored or sent to a text LLM.
- Cloud OCR (Google Vision, Gemini vision) sees the photo, so it sees the full number. The returned text is masked locally and never logged.
- Prompt and answer text are never logged by any provider adapter.
- The test suite blocks real network calls (`tests/conftest.py`), so a missing mock cannot spend API quota or send data anywhere.
