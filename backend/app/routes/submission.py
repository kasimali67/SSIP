"""Submission automation route.

POST /api/v1/submission/execute
    Receives verified citizen data and drives the mock UIDAI portal up to the
    human-in-the-loop CAPTCHA/OTP step, then returns status "awaiting_human".
"""
from __future__ import annotations

import logging
from typing import Annotated

from fastapi import APIRouter, Depends, status
from fastapi.responses import JSONResponse
from starlette.concurrency import run_in_threadpool

from app.core.security import CurrentUser, get_current_user
from app.schemas.submission import SubmissionRequest, SubmissionResult
from app.services.submission import (
    PlaywrightUnavailableError,
    check_chromium,
    playwright_package_installed,
    run_submission,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/submission", tags=["submission"])

_FIX_HINT = "Run: pip install playwright==1.63.0 && python -m playwright install chromium"


def _unavailable(exc: PlaywrightUnavailableError) -> JSONResponse:
    return JSONResponse(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        content={
            "error": "playwright_unavailable",
            "reason": str(exc),
            "fix": _FIX_HINT,
        },
        headers={"Retry-After": "60"},
    )


@router.post("/execute", response_model=SubmissionResult)
async def execute_submission(
    body: SubmissionRequest,
    user: Annotated[CurrentUser, Depends(get_current_user)],
):
    try:
        return await run_in_threadpool(run_submission, body.citizen, body.portal_url)
    except PlaywrightUnavailableError as exc:
        logger.warning("Submission unavailable: %s", exc)
        return _unavailable(exc)


@router.get("/health")
async def submission_health(launch: bool = False):
    if not playwright_package_installed():
        return _unavailable(
            PlaywrightUnavailableError(
                "The playwright package is not installed. " + _FIX_HINT
            )
        )

    if not launch:
        return {"status": "ok"}

    try:
        version = await run_in_threadpool(check_chromium)
    except PlaywrightUnavailableError as exc:
        logger.warning("Chromium unavailable: %s", exc)
        return _unavailable(exc)

    return {"chromium": "ok", "version": version}
