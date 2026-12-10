"""Async engine and session dependency for both profiles.

APP_PROFILE=demo -> SQLite file via aiosqlite (no database server). Tables are
                    created at startup by ``init_demo_database``; the pgvector
                    table (document_chunk) and Supabase's auth.users are skipped.
APP_PROFILE=full -> Postgres (Supabase) via asyncpg; schema comes from Alembic.
  DB_SSL_REQUIRED=true        -> Supabase (TLS required)
  DB_TRANSACTION_POOLER=true  -> Supabase port 6543 (no prepared statements)
Prefer Supabase's *Session* pooler (port 5432) and leave the second flag off.
"""
from __future__ import annotations

from collections.abc import AsyncIterator
from functools import lru_cache
from typing import Any
from uuid import uuid4

from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.pool import NullPool

from app.core.config import get_settings

# Tables that only exist on Postgres (pgvector column, Supabase-owned schema).
POSTGRES_ONLY_TABLES = frozenset({"document_chunk", "auth.users"})


def _connect_args() -> dict[str, Any]:
    settings = get_settings()
    args: dict[str, Any] = {}
    if settings.db_ssl_required:
        args["ssl"] = "require"
    if settings.db_transaction_pooler:
        # PgBouncer transaction mode cannot keep prepared statements between transactions.
        args["statement_cache_size"] = 0
        args["prepared_statement_name_func"] = lambda: f"__asyncpg_{uuid4()}__"
    return args


@lru_cache
def get_engine() -> AsyncEngine:
    settings = get_settings()
    url = settings.effective_database_url
    if settings.uses_sqlite:
        settings.backend_path(settings.sqlite_path).parent.mkdir(parents=True, exist_ok=True)
        return create_async_engine(url, connect_args={"timeout": 15})
    if settings.db_transaction_pooler:
        return create_async_engine(url, poolclass=NullPool, connect_args=_connect_args())
    return create_async_engine(
        url,
        pool_pre_ping=True,
        pool_size=5,
        max_overflow=5,
        connect_args=_connect_args(),
    )


@lru_cache
def get_sessionmaker() -> async_sessionmaker[AsyncSession]:
    return async_sessionmaker(get_engine(), expire_on_commit=False)


# Backwards-compatible alias for callers that use the previous name.
get_session_factory = get_sessionmaker


async def get_session() -> AsyncIterator[AsyncSession]:
    async with get_sessionmaker()() as session:
        yield session


async def init_demo_database() -> None:
    """Create the portable tables in the demo SQLite file (idempotent)."""
    from app.models import Base

    settings = get_settings()
    if not settings.uses_sqlite:
        return
    tables = [table for key, table in Base.metadata.tables.items() if key not in POSTGRES_ONLY_TABLES]
    async with get_engine().begin() as connection:
        await connection.run_sync(lambda sync_conn: Base.metadata.create_all(sync_conn, tables=tables))


def reset_engine_cache() -> None:
    """For tests and the demo reset: forget the cached engine and sessionmaker."""
    get_sessionmaker.cache_clear()
    get_engine.cache_clear()
