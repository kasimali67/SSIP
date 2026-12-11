"""Knowledge-base loading and chunking, shared by the local index and the pgvector ingest.

Sources:
  backend/data/kb/**/*.md        official pages as markdown with front-matter
                                 (title, source_url, fetched_at, language, service)
  CHECKLISTS_DIR (optional)      extra notes; the old demo checklists were retired in
                                 Phase 7 and are now test fixtures only
  A document with `status: retired` in its front-matter is never indexed.

Chunks are short (the multilingual embedding model was trained on ~128-token inputs)
and each carries its document title, so a chunk still makes sense on its own.
"""
from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field
from pathlib import Path

from app.services.retrieval.blend import SERVICE_LABELS

# 3: knowledge-base chunks carry a service label in English, Hindi and Gujarati (blend.py).
CHUNKER_VERSION = "3"
MAX_CHUNK_CHARS = 700
OVERLAP_CHARS = 120

_FRONT_MATTER = re.compile(r"\A---\s*\n(.*?)\n---\s*\n", re.DOTALL)


@dataclass(frozen=True)
class SourceDocument:
    source: str  # stable id, e.g. "kb/income-certificate.md"
    title: str
    text: str
    meta: dict[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class Chunk:
    content: str
    source: str
    title: str
    source_url: str = ""
    language: str = ""
    service: str = ""


def parse_front_matter(raw: str) -> tuple[dict[str, str], str]:
    match = _FRONT_MATTER.match(raw)
    if not match:
        return {}, raw
    meta: dict[str, str] = {}
    for line in match.group(1).splitlines():
        if ":" in line:
            key, value = line.split(":", 1)
            meta[key.strip()] = value.strip().strip('"').strip("'")
    return meta, raw[match.end():]


def _title_from(text: str, fallback: str) -> str:
    for line in text.splitlines():
        if line.startswith("#"):
            return line.lstrip("#").strip()
    return fallback


def load_sources(data_dirs: list[Path]) -> list[SourceDocument]:
    """Source ids are relative to each folder's parent, e.g. "kb/x.md", "checklists/y.md"."""
    documents: list[SourceDocument] = []
    for directory in data_dirs:
        if not directory.exists():
            continue
        for path in sorted(directory.rglob("*.md")):
            if path.name.lower() == "readme.md":
                continue
            meta, body = parse_front_matter(path.read_text(encoding="utf-8"))
            if meta.get("status") == "retired":
                continue
            source = path.relative_to(directory.parent).as_posix()
            documents.append(SourceDocument(source, meta.get("title") or _title_from(body, path.stem), body, meta))
    return documents


def sources_hash(documents: list[SourceDocument], model_name: str) -> str:
    digest = hashlib.sha256(f"{CHUNKER_VERSION}|{model_name}".encode())
    for document in documents:
        digest.update(document.source.encode())
        digest.update(document.text.encode())
        digest.update(repr(sorted(document.meta.items())).encode())
    return digest.hexdigest()


def _paragraphs(text: str) -> list[str]:
    blocks = [block.strip() for block in re.split(r"\n\s*\n", text) if block.strip()]
    pieces: list[str] = []
    for block in blocks:
        if len(block) <= MAX_CHUNK_CHARS:
            pieces.append(block)
            continue
        # Long block: split on line breaks, then sentences.
        for line in block.splitlines():
            line = line.strip()
            if len(line) <= MAX_CHUNK_CHARS:
                if line:
                    pieces.append(line)
                continue
            pieces.extend(s for s in re.split(r"(?<=[.!?।])\s+", line) if s)
    return pieces


def chunk_document(document: SourceDocument) -> list[Chunk]:
    chunks: list[str] = []
    current = ""
    for piece in _paragraphs(document.text):
        if current and len(current) + len(piece) + 1 > MAX_CHUNK_CHARS:
            chunks.append(current)
            tail = current[-OVERLAP_CHARS:]
            current = f"{tail[tail.find(' ') + 1:]}\n{piece}" if " " in tail else piece
        else:
            current = f"{current}\n{piece}".strip()
    if current:
        chunks.append(current)
    meta = document.meta
    label = SERVICE_LABELS.get(meta.get("service", ""), "")
    header = f"{document.title}\n{label}" if label else document.title
    return [
        Chunk(
            content=f"{header}\n{text}" if not text.startswith(f"# {document.title}") else (f"{label}\n{text}" if label else text),
            source=document.source,
            title=document.title,
            source_url=meta.get("source_url", ""),
            language=meta.get("language", ""),
            service=meta.get("service", ""),
        )
        for text in chunks
    ]


def chunk_all(documents: list[SourceDocument]) -> list[Chunk]:
    return [chunk for document in documents for chunk in chunk_document(document)]
