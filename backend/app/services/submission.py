"""Playwright-based submission worker (lazy-loaded so the app boots without it).

Playwright is imported only inside the worker thread, so a missing package or
browser never prevents the FastAPI app from importing. The browser is driven on
a private Proactor event loop in a dedicated thread.
"""
from __future__ import annotations

import asyncio
import base64
import importlib.util
import logging
import os
import re
from collections.abc import Awaitable
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import NoReturn, TypeVar
from urllib.parse import urlparse

from app.schemas.submission import CitizenPayload, SubmissionResult

logger = logging.getLogger(__name__)

_BACKEND_DIR = Path(__file__).resolve().parents[2]
_DEFAULT_BROWSERS_PATH = _BACKEND_DIR / ".playwright-browsers"
_DEFAULT_PORTAL_URL = "http://localhost:3000/mock-id-portal.html"

# Demo-sandbox origins only. Anything else is refused before Playwright runs.
_ALLOWED_ORIGINS = frozenset({"http://localhost:3000", "http://127.0.0.1:3000"})

_SEL_NAME = "#fullName"
_SEL_DOB = "#dob"
_SEL_ADDRESS = "#address"

_executor: ThreadPoolExecutor | None = None
_T = TypeVar("_T")


class PlaywrightUnavailableError(RuntimeError):
    """Playwright or its browser is not usable in this environment."""


def playwright_package_installed() -> bool:
    return importlib.util.find_spec("playwright") is not None


def _ensure_browsers_path() -> str:
    os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", str(_DEFAULT_BROWSERS_PATH))
    return os.environ["PLAYWRIGHT_BROWSERS_PATH"]


def _get_executor() -> ThreadPoolExecutor:
    global _executor
    if _executor is None:
        _executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="playwright")
    return _executor


def shutdown_playwright_executor() -> None:
    global _executor
    if _executor is not None:
        _executor.shutdown(wait=False, cancel_futures=True)
        _executor = None


def _loop_factory() -> asyncio.AbstractEventLoop:
    if os.name == "nt":
        return asyncio.ProactorEventLoop()
    return asyncio.new_event_loop()


def run_playwright_job(job: Awaitable[_T]) -> _T:
    """Run an async Playwright job on a private event loop in a worker thread."""

    def _run() -> _T:
        with asyncio.Runner(loop_factory=_loop_factory) as runner:
            return runner.run(job)

    return _get_executor().submit(_run).result()


def _normalise_dob(raw: str) -> str:
    raw = raw.strip()
    if re.match(r"^\d{2}/\d{2}/\d{4}$", raw):
        return raw
    m = re.match(r"^(\d{4})-(\d{2})-(\d{2})$", raw)
    if m:
        return f"{m.group(3)}/{m.group(2)}/{m.group(1)}"
    return raw


async def _drive_demo_portal(
    citizen: CitizenPayload, portal_url: str
) -> SubmissionResult:
    from playwright.async_api import TimeoutError as PWTimeout
    from playwright.async_api import async_playwright

    try:
        async with async_playwright() as pw:
            browser = await pw.chromium.launch(headless=True)
            context = await browser.new_context()
            page = await context.new_page()

            await page.goto(portal_url, wait_until="domcontentloaded", timeout=15_000)

            await page.fill(_SEL_NAME, citizen.name)
            await page.fill(_SEL_DOB, _normalise_dob(citizen.dob))
            if citizen.address:
                await page.fill(_SEL_ADDRESS, citizen.address)

            screenshot_bytes = await page.screenshot(full_page=True)
            screenshot_b64 = base64.b64encode(screenshot_bytes).decode()
            final_url = page.url

            await context.close()
            await browser.close()

            # Human-in-the-loop: the CAPTCHA/OTP step is intentionally not
            # automated. An operator completes it in the opened portal.
            return SubmissionResult(
                success=False,
                status="awaiting_human",
                detail="CAPTCHA/OTP step detected; operator required",
                final_url=final_url,
                screenshot_b64=screenshot_b64,
            )
    except PWTimeout as exc:
        raise PlaywrightUnavailableError(
            f"Portal did not respond within the timeout window: {exc}"
        ) from exc


async def _chromium_version() -> str:
    from playwright.async_api import async_playwright

    async with async_playwright() as pw:
        browser = await pw.chromium.launch(headless=True)
        version = browser.version
        await browser.close()
    return version


def _raise_playwright_failure(exc: Exception) -> NoReturn:
    message = str(exc)
    if isinstance(exc, ImportError):
        raise PlaywrightUnavailableError("Playwright import failed.") from exc
    if isinstance(exc, NotImplementedError):
        raise PlaywrightUnavailableError(message) from exc
    if "Executable doesn't exist" in message:
        raise PlaywrightUnavailableError(
            "Chromium browser not installed. Run: python -m playwright install chromium"
        ) from exc
    raise PlaywrightUnavailableError(message) from exc


def check_chromium() -> str:
    if not playwright_package_installed():
        raise PlaywrightUnavailableError(
            "The playwright package is not installed. "
            "Run: pip install playwright==1.63.0 && python -m playwright install chromium"
        )
    _ensure_browsers_path()
    try:
        return run_playwright_job(_chromium_version())
    except PlaywrightUnavailableError:
        raise
    except Exception as exc:  # noqa: BLE001
        _raise_playwright_failure(exc)


def run_submission(
    citizen: CitizenPayload,
    portal_url: str = _DEFAULT_PORTAL_URL,
) -> SubmissionResult:
    if not playwright_package_installed():
        raise PlaywrightUnavailableError(
            "The playwright package is not installed. "
            "Run: pip install playwright==1.63.0 && python -m playwright install chromium"
        )

    origin = urlparse(portal_url)
    origin_key = f"{origin.scheme}://{origin.netloc}"
    if origin_key not in _ALLOWED_ORIGINS:
        raise PlaywrightUnavailableError(f"Portal origin not allowlisted: {origin_key}")

    _ensure_browsers_path()

    try:
        return run_playwright_job(_drive_demo_portal(citizen, portal_url))
    except PlaywrightUnavailableError:
        raise
    except Exception as exc:
        logger.exception("Playwright submission failed")
        return SubmissionResult(
            success=False, status="failed", detail=str(exc), error=str(exc)
        )
