"""One error shape for every failure: {"code": <HTTP status>, "message": str, "details": {...}}.

`error_response` builds every error body; `install_error_handlers` registers it for
HTTPException (ours and Starlette's 404/405), request validation errors and anything
unexpected. Every body carries `details.request_id` so a citizen's screenshot can be matched
to a log line. Unexpected errors never show internals: the message is generic and the
exception type goes to the log only.
"""
from __future__ import annotations

import logging
from typing import Any

from fastapi import FastAPI, Request, status
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.request_context import current_request_id

logger = logging.getLogger("app.errors")

GENERIC_MESSAGE = "Something went wrong on our side. Please try again in a minute."


def error_response(
    status_code: int,
    message: str,
    details: dict[str, Any] | None = None,
    headers: dict[str, str] | None = None,
) -> JSONResponse:
    body_details: dict[str, Any] = dict(details or {})
    request_id = current_request_id()
    if request_id:
        body_details.setdefault("request_id", request_id)
    return JSONResponse(
        status_code=status_code,
        content={"code": status_code, "message": message, "details": jsonable_encoder(body_details)},
        headers=headers,
    )


async def _http_exception(request: Request, exc: StarletteHTTPException) -> JSONResponse:
    detail = exc.detail
    if isinstance(detail, dict):
        message = str(detail.get("message", "The request failed."))
        details = {key: value for key, value in detail.items() if key != "message"}
    else:
        message, details = str(detail), {}
    return error_response(exc.status_code, message, details, headers=getattr(exc, "headers", None))


async def _validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
    # Field locations and error types only: echoing the rejected input could repeat personal data.
    errors = [{"loc": list(error.get("loc", ())), "type": error.get("type", ""), "msg": error.get("msg", "")} for error in exc.errors()]
    return error_response(422, "Request validation failed", {"errors": errors})


async def _unexpected_error(request: Request, exc: Exception) -> JSONResponse:
    # Runs in Starlette's outermost ServerErrorMiddleware, after the request context ended:
    # the id comes from request.state, and the header is added here.
    request_id = str(getattr(request.state, "request_id", "") or "")
    logger.error("unhandled_error", extra={"error_type": type(exc).__name__, "request_id": request_id})
    return error_response(
        status.HTTP_500_INTERNAL_SERVER_ERROR,
        GENERIC_MESSAGE,
        {"request_id": request_id} if request_id else None,
        headers={"X-Request-ID": request_id} if request_id else None,
    )


def install_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(StarletteHTTPException, _http_exception)  # type: ignore[arg-type]
    app.add_exception_handler(RequestValidationError, _validation_error)  # type: ignore[arg-type]
    app.add_exception_handler(Exception, _unexpected_error)
