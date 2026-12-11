# Round 2 setup: switching from the demo profile to the full profile

Round 1 runs with `APP_PROFILE=demo`, which uses SQLite and a local index and needs no database server. Round 2 needs only the configuration below; no application code changes.

You will need: a free Supabase project, a Sarvam AI key (optional; without it, answers use LLM-direct), and the Gemini and Groq keys you already use.

## 1. Create the Supabase project

1. Go to https://supabase.com, create a project and choose a region close to India (e.g. Mumbai).
2. Save the database password somewhere safe. It goes only into `backend/.env`.
3. Open **Project Settings → API** and copy the **Project URL** (for `SUPABASE_URL`).
4. Open **Connect → Session pooler** and copy the connection string (port **5432**).

## 2. Enable pgvector

In the Supabase **SQL editor**, run:

```sql
create extension if not exists vector;
```

(The first Alembic migration also runs this. Running it by hand first makes errors easier to read.)

## 3. Fill in `backend/.env`

Add or change these lines (never commit this file):

```dotenv
APP_PROFILE=full
FEATURE_PRESET=round2

# Session pooler string; change the scheme to postgresql+asyncpg://
DATABASE_URL=postgresql+asyncpg://postgres.<project-ref>:<password>@aws-0-<region>.pooler.supabase.com:5432/postgres
DB_SSL_REQUIRED=true
DB_TRANSACTION_POOLER=false

SUPABASE_URL=https://<project-ref>.supabase.co
SUPABASE_KEY=<anon public key>
# Only for older projects that still sign JWTs with HS256:
SUPABASE_JWT_SECRET=

SARVAM_API_KEY=<your Sarvam key>

# Leave these empty so the profile defaults apply:
AUTH_MODE=
RAG_OUTPUT_STRATEGY=
OCR_PROVIDER_CHAIN=
```

If you use Google Vision, also set `GOOGLE_APPLICATION_CREDENTIALS` to the path of the service-account JSON file.

In `frontend/.env.local`, set `NEXT_PUBLIC_SUPABASE_URL` and `NEXT_PUBLIC_SUPABASE_ANON_KEY` so the login page can sign in (see `frontend/.env.local.example`).

## 4. Run the migrations

```powershell
cd backend
.\.venv\Scripts\alembic.exe upgrade head
```

This creates `profile`, `document`, `ocr_extraction`, `audit_log` and `document_chunk` (vector(384) with an HNSW cosine index, plus the page `title` and official `source_url` of each chunk since migration `b7e4c2d9a1f6`, so answer source chips link to the official page as in the demo profile).

## 5. Load the knowledge base into pgvector

```powershell
.\.venv\Scripts\python.exe scripts\ingest_documents.py --target pgvector
```

This replaces every row in `document_chunk` with the chunks of the official pages in `backend/data/kb/` (14 pages, 387 chunks on 2026-12-11; the local index has the same chunks). Run it again whenever `backend/data/kb/` changes. To refresh the pages themselves: `backend/scripts/fetch_sources.py` (polite fetch, 25-page limit, raw files stay git-ignored), then `backend/scripts/build_kb.py`. Earlier rows were made with the English-only model, and the replace step removes them, so always use this script rather than inserting by hand.

## 6. Start and check `/health`

```powershell
.\.venv\Scripts\uvicorn.exe app.main:app --port 8000
```

Open http://localhost:8000/health. It should report:

- `"profile": "full"`, `"preset": "round2"`
- `providers.database: "postgres"`, `providers.retrieval: "pgvector"`
- `providers.translation: "sarvam"` (or `"llm_direct"` without a Sarvam key)
- `providers.speech: "sarvam"` (needs `FEATURE_SARVAM_VOICE`, which `round2` turns on)
- `providers.auth: "supabase"`
- `index_size` equal to the number of chunks the ingest printed

No key values appear in this response.

## 7. Roll back to the demo profile

Set two lines back and restart the backend:

```dotenv
APP_PROFILE=demo
FEATURE_PRESET=round1
```

The SQLite file and the local index are still in `backend/data/`, so the demo works immediately. Nothing in Supabase is deleted.

## Troubleshooting

| Symptom | Likely cause |
|---|---|
| Startup error "DATABASE_URL is required when APP_PROFILE=full" | `DATABASE_URL` is empty. |
| `/health` shows `index_size: null` | The database is unreachable or the migrations were not run. |
| Every answer says "could not find this" | The ingest was not run (`document_chunk` is empty). |
| `prepared statement ... already exists` | You used the transaction pooler (port 6543). Use the session pooler (5432), or set `DB_TRANSACTION_POOLER=true`. |
| 401 on every request | `SUPABASE_URL` is wrong, or the frontend is not sending the Supabase session token. |
