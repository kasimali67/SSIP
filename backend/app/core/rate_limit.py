"""Per-IP rate limits for the expensive endpoints (document reading and answers).

Sliding one-minute window kept in memory (one backend process, as in the demo and a
single-instance deployment). The client address is used only as an in-memory key for at
most one minute: it is never logged or stored. Over the limit: HTTP 429 with the standard
error shape and a Retry-After header.

Behind a reverse proxy every request comes from the proxy's address; a multi-instance or
proxied deployment needs a shared store and the proxy's client header (see DECISIONS.md).
"""
from __future__ import annotations

import asyncio
import math
import time
from collections import defaultdict, deque
from collections.abc import Callable, Coroutine
from typing import Annotated, Any

from fastapi import Depends, HTTPException, Request, status

from app.core.config import Settings, get_settings

WINDOW_SECONDS = 60.0


class SlidingWindowLimiter:
    def __init__(self, clock: Callable[[], float] = time.monotonic) -> None:
        self._clock = clock
        self._hits: dict[str, deque[float]] = defaultdict(deque)
        self._lock = asyncio.Lock()

    async def check(self, key: str, limit: int) -> float | None:
        """Records a hit; returns None when allowed, else seconds until the next free slot."""
        if limit <= 0:
            return None
        now = self._clock()
        async with self._lock:
            hits = self._hits[key]
            while hits and now - hits[0] >= WINDOW_SECONDS:
                hits.popleft()
            if len(hits) >= limit:
                return max(WINDOW_SECONDS - (now - hits[0]), 0.0)
            hits.append(now)
            if len(self._hits) > 10_000:  # bound memory: drop keys with no recent hits
                for stale in [k for k, v in self._hits.items() if not v or now - v[-1] >= WINDOW_SECONDS]:
                    del self._hits[stale]
            return None

    def reset(self) -> None:
        self._hits.clear()


_limiter = SlidingWindowLimiter()


def get_limiter() -> SlidingWindowLimiter:
    return _limiter


def _client_key(request: Request) -> str:
    return request.client.host if request.client else "unknown"


def rate_limit(bucket: str, setting: str) -> Callable[..., Coroutine[Any, Any, None]]:
    """FastAPI dependency: `Depends(rate_limit("ocr", "rate_limit_ocr_per_minute"))`."""

    async def dependency(
        request: Request,
        settings: Annotated[Settings, Depends(get_settings)],
        limiter: Annotated[SlidingWindowLimiter, Depends(get_limiter)],
    ) -> None:
        limit = int(getattr(settings, setting))
        wait = await limiter.check(f"{bucket}:{_client_key(request)}", limit)
        if wait is not None:
            retry_after = max(1, math.ceil(wait))
            raise HTTPException(
                status.HTTP_429_TOO_MANY_REQUESTS,
                {"message": "Too many requests. Please wait a minute and try again.", "retry_after": retry_after, "limit_per_minute": limit},
                headers={"Retry-After": str(retry_after)},
            )

    return dependency
