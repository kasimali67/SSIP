"""Build the retrieval index from backend/data/kb (official pages) and the optional CHECKLISTS_DIR.

Usage (from backend/):
  python -m scripts.ingest_documents --target local      # demo: rebuild data/index/
  python -m scripts.ingest_documents --target pgvector   # full: replace rows in document_chunk

Both targets use the same chunker and the same multilingual embedding model, so the
demo index and the Supabase table hold identical chunks.
"""
from __future__ import annotations

import argparse
import asyncio
import shutil
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from sqlalchemy import delete  # noqa: E402

from app.core.config import get_settings  # noqa: E402
from app.services.retrieval.chunking import chunk_all, load_sources  # noqa: E402

BATCH_SIZE = 32


def _source_dirs() -> list[Path]:
    settings = get_settings()
    return [settings.backend_path(settings.kb_dir), settings.backend_path(settings.checklists_dir)]


def ingest_local(force: bool) -> int:
    from app.services.retrieval import build_local_index

    settings = get_settings()
    if force:
        shutil.rmtree(settings.backend_path(settings.index_dir), ignore_errors=True)
    index = build_local_index(settings)
    index.ensure_ready()
    stats = index.stats()
    print(f"Local index ready: {stats['chunks']} chunks (model {settings.embeddings_model})")
    return int(stats["chunks"] or 0)


async def ingest_pgvector() -> int:
    from app.db import get_session_factory
    from app.models.document_chunk import DocumentChunk
    from app.services.embeddings import get_embeddings_batch

    chunks = chunk_all(load_sources(_source_dirs()))
    if not chunks:
        print("No knowledge-base documents found to ingest.")
        return 0
    inserted = 0
    async with get_session_factory()() as session:
        await session.execute(delete(DocumentChunk))  # replace: old rows used another model
        for start in range(0, len(chunks), BATCH_SIZE):
            batch = chunks[start : start + BATCH_SIZE]
            embeddings = await asyncio.to_thread(get_embeddings_batch, [chunk.content for chunk in batch])
            session.add_all(
                DocumentChunk(
                    content=chunk.content,
                    embedding=embedding,
                    source=chunk.source,
                    title=chunk.title or None,
                    source_url=chunk.source_url or None,
                )
                for chunk, embedding in zip(batch, embeddings, strict=True)
            )
            inserted += len(batch)
            print(f"Prepared {inserted}/{len(chunks)} chunks")
        await session.commit()
    print(f"pgvector ingest complete: {inserted} chunks")
    return inserted


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--target", choices=["local", "pgvector"], required=True)
    parser.add_argument("--force", action="store_true", help="local: delete the index first and rebuild")
    args = parser.parse_args()
    if args.target == "local":
        ingest_local(args.force)
    else:
        asyncio.run(ingest_pgvector())


if __name__ == "__main__":
    main()
